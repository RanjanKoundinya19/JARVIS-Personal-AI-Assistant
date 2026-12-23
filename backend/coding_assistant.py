import ast
import re
import json
from typing import Dict, Any, List, Optional
import requests
from config import GEMINI_API_KEY, GEMINI_MODEL, FALLBACK_MODELS
from database import get_setting

def analyze_python_ast(code: str) -> List[Dict[str, Any]]:
    errors = []
    try:
        ast.parse(code)
    except SyntaxError as e:
        errors.append({
            "line": e.lineno or 1,
            "column": e.offset or 1,
            "severity": "CRITICAL",
            "type": "SyntaxError",
            "description": f"Syntax Error: {e.msg}",
            "suggestion": "Check for missing colons (:), unclosed quotes/brackets, or invalid statements."
        })
    except IndentationError as e:
        errors.append({
            "line": e.lineno or 1,
            "column": e.offset or 1,
            "severity": "CRITICAL",
            "type": "IndentationError",
            "description": f"Indentation Error: {e.msg}",
            "suggestion": "Ensure consistent use of 4 spaces for indentation blocks."
        })
    
    # Heuristic checks
    lines = code.splitlines()
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        # Single '=' in 'if'
        if re.search(r"\bif\s+[^=!<>\n]+=[^=]", stripped):
            errors.append({
                "line": idx,
                "column": 1,
                "severity": "HIGH",
                "type": "LogicError",
                "description": "Accidental assignment in condition statement.",
                "suggestion": "Use '==' for comparison instead of single '='."
            })
        # Bare except
        if stripped.startswith("except:"):
            errors.append({
                "line": idx,
                "column": 1,
                "severity": "MEDIUM",
                "type": "BestPractice",
                "description": "Bare 'except:' catches all exceptions including system interrupts.",
                "suggestion": "Specify exception type, e.g., 'except Exception as e:'."
            })
    return errors

def analyze_c_cpp_static(code: str, is_cpp: bool = False) -> List[Dict[str, Any]]:
    errors = []
    lines = code.splitlines()
    lang = "C++" if is_cpp else "C"

    # Brace balance
    open_braces = code.count('{')
    close_braces = code.count('}')
    if open_braces != close_braces:
        errors.append({
            "line": len(lines),
            "column": 1,
            "severity": "CRITICAL",
            "type": "BraceMismatch",
            "description": f"Mismatched curly braces: {open_braces} open '{{' vs {close_braces} close '}}'.",
            "suggestion": "Close every open brace block."
        })

    # Header check
    if "printf" in code and "<stdio.h>" not in code:
        errors.append({
            "line": 1,
            "column": 1,
            "severity": "HIGH",
            "type": "MissingHeader",
            "description": "Using 'printf' without including <stdio.h>.",
            "suggestion": "Add '#include <stdio.h>' at top of file."
        })
    if is_cpp and ("cout" in code or "cin" in code) and "<iostream>" not in code:
        errors.append({
            "line": 1,
            "column": 1,
            "severity": "HIGH",
            "type": "MissingHeader",
            "description": "Using 'std::cout' or 'cin' without including <iostream>.",
            "suggestion": "Add '#include <iostream>' at top of file."
        })

    # Memory allocation without free
    if "malloc(" in code and "free(" not in code:
        errors.append({
            "line": 1,
            "column": 1,
            "severity": "MEDIUM",
            "type": "MemoryLeak",
            "description": "Dynamic memory allocated via 'malloc' is never released.",
            "suggestion": "Invoke 'free(ptr);' before function returns to avoid memory leaks."
        })
    if is_cpp and "new " in code and "delete" not in code:
        errors.append({
            "line": 1,
            "column": 1,
            "severity": "MEDIUM",
            "type": "MemoryLeak",
            "description": "Object allocated with 'new' is not freed with 'delete'.",
            "suggestion": "Use smart pointers ('std::unique_ptr') or call 'delete ptr;'."
        })

    # Line-by-line checks
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("#"):
            continue

        # Semicolon check on statement lines
        if not stripped.endswith(";") and not stripped.endswith("{") and not stripped.endswith("}") and not stripped.endswith(":"):
            if not any(stripped.startswith(k) for k in ["if", "for", "while", "else", "switch", "case"]):
                errors.append({
                    "line": idx,
                    "column": len(line),
                    "severity": "HIGH",
                    "type": "MissingSemicolon",
                    "description": f"Missing terminating semicolon ';' at line {idx}.",
                    "suggestion": f"Add ';' to the end of statement: '{stripped};'"
                })
                
        # Assignment in condition
        if re.search(r"\bif\s*\([^=!<>]+\=[^=]", stripped):
            errors.append({
                "line": idx,
                "column": 1,
                "severity": "HIGH",
                "type": "LogicError",
                "description": "Probable unintended assignment inside condition.",
                "suggestion": "Replace '=' with '=='."
            })

    return errors

def analyze_java_static(code: str) -> List[Dict[str, Any]]:
    errors = []
    lines = code.splitlines()

    # Brace check
    if code.count('{') != code.count('}'):
        errors.append({
            "line": len(lines),
            "column": 1,
            "severity": "CRITICAL",
            "type": "BraceMismatch",
            "description": f"Brace mismatch: {code.count('{')} '{{' vs {code.count('}')} '}}'.",
            "suggestion": "Check class and method closure braces."
        })

    # Scanner import
    if "Scanner " in code and "java.util.Scanner" not in code and "java.util.*" not in code:
        errors.append({
            "line": 1,
            "column": 1,
            "severity": "HIGH",
            "type": "MissingImport",
            "description": "Scanner class used without importing java.util.Scanner.",
            "suggestion": "Add 'import java.util.Scanner;' at the top."
        })

    # Main method signature check
    if "main(" in code:
        if not re.search(r"public\s+static\s+void\s+main\s*\(\s*String\s*(\[\s*\]\s*\w+|\w+\s*\[\s*\])", code):
            errors.append({
                "line": 1,
                "column": 1,
                "severity": "HIGH",
                "type": "MainSignatureError",
                "description": "Invalid main method declaration.",
                "suggestion": "Declare main as: 'public static void main(String[] args)'."
            })

    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("import") or stripped.startswith("package"):
            continue
        if not stripped.endswith(";") and not stripped.endswith("{") and not stripped.endswith("}"):
            if not any(stripped.startswith(k) for k in ["public class", "class", "interface", "if", "for", "while", "else", "try", "catch", "finally", "@"]):
                errors.append({
                    "line": idx,
                    "column": len(line),
                    "severity": "HIGH",
                    "type": "MissingSemicolon",
                    "description": f"Missing semicolon ';' at line {idx}.",
                    "suggestion": "Add ';' to terminate Java statement."
                })
    return errors

def generate_local_line_by_line(code: str, language: str) -> Dict[str, str]:
    """Generates educational line-by-line explanation when offline."""
    lines = code.splitlines()
    explanations = {}
    for idx, raw_line in enumerate(lines, 1):
        line = raw_line.strip()
        if not line:
            explanations[str(idx)] = "Empty line for formatting readability."
        elif line.startswith("#include") or line.startswith("import"):
            explanations[str(idx)] = f"Imports library or header module required for external routines: `{line}`."
        elif "def " in line or "void " in line or "int " in line and "(" in line:
            explanations[str(idx)] = f"Function / method definition defining inputs and return type: `{line}`."
        elif "if " in line:
            explanations[str(idx)] = "Conditional branch evaluation statement."
        elif "for " in line or "while " in line:
            explanations[str(idx)] = "Loop construct iterating over elements or executing while condition is true."
        elif "return" in line:
            explanations[str(idx)] = "Terminates current function execution and outputs result value."
        elif "print" in line or "cout" in line or "System.out" in line:
            explanations[str(idx)] = "Standard I/O stream statement printing data to console terminal."
        else:
            explanations[str(idx)] = f"Execution statement: `{line}`"
    return explanations

def analyze_code_with_ai(code: str, language: str) -> Optional[Dict[str, Any]]:
    """Calls Gemini API for deep semantic code inspection and error correction."""
    api_key = get_setting("gemini_api_key", GEMINI_API_KEY)
    if not api_key or len(api_key) < 15 or " " in api_key:
        return None

    prompt = f"""
You are J.A.R.V.I.S., Tony Stark's hyper-intelligent AI operating system.
Perform an exhaustive code audit on this {language} code.

Code:
```{language}
{code}
```

Return ONLY a valid JSON object with the following schema:
{{
    "has_errors": boolean,
    "error_summary": "Crisp plain English explanation of all bugs and root causes",
    "errors": [
        {{
            "line": integer,
            "column": integer,
            "severity": "CRITICAL" | "HIGH" | "MEDIUM" | "LOW",
            "type": "SyntaxError" | "LogicError" | "MemoryLeak" | "TypeMismatch" | "SecurityRisk",
            "description": "Clear explanation of the error",
            "suggestion": "How to fix it"
        }}
    ],
    "corrected_code": "The complete, fully corrected, and optimized code",
    "line_by_line_explanation": {{
        "1": "Explanation of line 1",
        "2": "Explanation of line 2"
    }},
    "best_practices": [
        "Optimization or clean code tip 1",
        "Optimization or clean code tip 2"
    ]
}}
"""
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}
    }
    models_to_try = [get_setting("gemini_model", GEMINI_MODEL)] + [m for m in FALLBACK_MODELS if m != GEMINI_MODEL]
    for m in models_to_try:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
            res = requests.post(url, json=payload, timeout=20)
            if res.status_code == 200:
                data = res.json()
                raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(raw_text)
        except Exception:
            continue
    return None

def diagnose_code(code: str, language: str) -> Dict[str, Any]:
    """Combines static linting, AST analysis, and AI reasoning to diagnose code in C, C++, Python, Java."""
    lang = language.lower().strip()
    
    # Run static checks first
    static_errors = []
    if "python" in lang or lang == "py":
        static_errors = analyze_python_ast(code)
    elif lang in ["c"]:
        static_errors = analyze_c_cpp_static(code, is_cpp=False)
    elif lang in ["c++", "cpp"]:
        static_errors = analyze_c_cpp_static(code, is_cpp=True)
    elif "java" in lang:
        static_errors = analyze_java_static(code)

    # Try deep AI analysis
    ai_result = analyze_code_with_ai(code, language)
    if ai_result:
        # Merge static errors if not already present
        if static_errors and not ai_result.get("errors"):
            ai_result["errors"] = static_errors
            ai_result["has_errors"] = True
        return {
            "success": True,
            "language": language,
            "source": "Gemini AI + Static AST Engine",
            **ai_result
        }

    # Offline Fallback Response
    has_err = len(static_errors) > 0
    if has_err:
        summary = f"Detected {len(static_errors)} structural or syntax discrepancies in your {language} code."
    else:
        summary = f"Static analysis complete. No compile-time syntax errors detected in your {language} script."

    # Construct clean corrected code if simple issues exist
    corrected = code
    if "python" in lang:
        # Simple auto-fix if missing colon after def/if/for
        corrected = re.sub(r"^(def\s+\w+\(.*?\))(?!\:)$", r"\1:", corrected, flags=re.MULTILINE)
        corrected = re.sub(r"^(if\s+.*?)(?!\:)$", r"\1:", corrected, flags=re.MULTILINE)
        corrected = re.sub(r"^(for\s+.*?)(?!\:)$", r"\1:", corrected, flags=re.MULTILINE)
    elif lang in ["c", "c++", "cpp", "java"]:
        # Auto-append missing semicolons on simple return or assignment statements
        lines = []
        for line in code.splitlines():
            s = line.strip()
            if s and not s.endswith(";") and not s.endswith("{") and not s.endswith("}") and not s.startswith("#") and not s.startswith("//"):
                if any(s.startswith(k) for k in ["return", "int ", "float ", "double ", "char ", "printf", "cout"]):
                    lines.append(line + ";")
                    continue
            lines.append(line)
        corrected = "\n".join(lines)

    line_by_line = generate_local_line_by_line(code, language)

    return {
        "success": True,
        "language": language,
        "source": "J.A.R.V.I.S. Local Detective Engine",
        "has_errors": has_err,
        "error_summary": summary,
        "errors": static_errors,
        "corrected_code": corrected,
        "line_by_line_explanation": line_by_line,
        "best_practices": [
            f"Adhere to standard {language.upper()} naming conventions and idiomatic patterns.",
            "Always validate input boundaries to prevent runtime exceptions.",
            "Write modular functions with single responsibility."
        ]
    }
