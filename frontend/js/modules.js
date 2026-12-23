// ========================================================
// J.A.R.V.I.S. 8 ESSENTIAL MODULES CONTROLLER
// ========================================================

class JarvisModules {
  constructor() {
    this.currentPdfId = null;
    this.initEventListeners();
  }

  initEventListeners() {
    // Chat submit
    const chatBtn = document.getElementById('chat-send-btn');
    const chatInput = document.getElementById('chat-input-text');
    if (chatBtn && chatInput) {
      chatBtn.onclick = () => this.sendChatMessage();
      chatInput.onkeydown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          this.sendChatMessage();
        }
      };
    }

    // Coding Assistant Language selector
    const langSel = document.getElementById('code-lang-select');
    if (langSel) {
      langSel.onchange = () => this.loadCodeSample(langSel.value);
    }
  }

  // ----------------------------------------------------
  // MODULE 1: AI CHAT ASSISTANT
  // ----------------------------------------------------
  async sendChatMessage(customMsg = null) {
    const input = document.getElementById('chat-input-text');
    const msg = customMsg || (input ? input.value.trim() : '');
    if (!msg) return;

    if (input) input.value = '';

    this.appendChatBubble('user', msg);
    if (window.jarvisAudio) window.jarvisAudio.playBlip();
    if (window.arcReactor) window.arcReactor.setState('thinking');

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: msg, module: 'chat' })
      });
      const data = await res.json();
      if (data.success) {
        this.appendChatBubble('model', data.reply, data.source);
        if (window.arcReactor) {
          window.arcReactor.setState('idle');
          window.arcReactor.updateBubble(data.reply.slice(0, 100) + '...');
        }
      } else {
        this.appendChatBubble('model', 'Diagnostic error: ' + (data.detail || 'Service unavailable.'));
        if (window.arcReactor) window.arcReactor.setState('failed', 'Query failed.');
      }
    } catch (e) {
      this.appendChatBubble('model', 'Communication breakdown with neural server: ' + e.message);
      if (window.arcReactor) window.arcReactor.setState('failed', e.message);
    }
  }

  appendChatBubble(role, text, source = null) {
    const historyBox = document.getElementById('chat-history');
    if (!historyBox) return;

    const bubble = document.createElement('div');
    bubble.className = `chat-bubble chat-bubble-${role}`;

    const senderHeader = document.createElement('div');
    senderHeader.className = 'chat-bubble-sender';
    senderHeader.innerHTML = `
      <span>${role === 'user' ? 'USER' : 'J.A.R.V.I.S.'} ${source ? `<small>(${source})</small>` : ''}</span>
      <span>${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
    `;

    const contentDiv = document.createElement('div');
    contentDiv.innerHTML = this.renderMarkdown(text);

    bubble.appendChild(senderHeader);
    bubble.appendChild(contentDiv);
    historyBox.appendChild(bubble);
    historyBox.scrollTop = historyBox.scrollHeight;
  }

  async loadChatHistory() {
    try {
      const res = await fetch('/api/chat/history');
      if (res.ok) {
        const data = await res.json();
        const box = document.getElementById('chat-history');
        if (box) {
          box.innerHTML = '';
          data.history.forEach(h => this.appendChatBubble(h.role, h.message));
        }
      }
    } catch (e) {}
  }

  async clearChatHistory() {
    if (!confirm('Purge short-term conversational memory?')) return;
    try {
      await fetch('/api/chat/history', { method: 'DELETE' });
      const box = document.getElementById('chat-history');
      if (box) box.innerHTML = '';
      if (window.jarvisAudio) window.jarvisAudio.playBlip();
    } catch (e) {}
  }

  renderMarkdown(text) {
    // Quick, clean formatting for markdown bold, lists, and code blocks
    let formatted = text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');

    // Code blocks ```code```
    formatted = formatted.replace(/```([a-z]*)\n([\s\S]*?)```/gi, (match, lang, code) => {
      return `<pre><code>${code}</code></pre>`;
    });

    // Inline code `code`
    formatted = formatted.replace(/`([^`]+)`/g, '<code style="background:rgba(0,240,255,0.1); padding:2px 5px; border-radius:3px;">$1</code>');

    // Bold **text**
    formatted = formatted.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

    // Headings ###
    formatted = formatted.replace(/^### (.*$)/gim, '<h4 style="color:var(--cyan-core); margin:8px 0 4px;">$1</h4>');
    formatted = formatted.replace(/^## (.*$)/gim, '<h3 style="color:var(--cyan-core); margin:10px 0 6px;">$1</h3>');

    // Bullet points
    formatted = formatted.replace(/^\- (.*$)/gim, '• $1<br/>');

    // Line breaks
    formatted = formatted.replace(/\n/g, '<br/>');

    return formatted;
  }

  // ----------------------------------------------------
  // MODULE 2: VOICE ASSISTANT STUDIO
  // ----------------------------------------------------
  testVocalSynthesis() {
    if (window.voiceAssistant) {
      window.voiceAssistant.speak("J.A.R.V.I.S. voice synthesis online. Audio telemetry is operating at 100% capacity.");
    }
  }

  applyVoiceSettings() {
    const sel = document.getElementById('voice-select');
    const pitch = document.getElementById('voice-pitch-slider');
    const rate = document.getElementById('voice-rate-slider');

    if (window.voiceAssistant) {
      if (sel) {
        const v = window.voiceAssistant.voices.find(x => x.name === sel.value);
        if (v) {
          window.voiceAssistant.selectedVoice = v;
          localStorage.setItem('jarvis_preferred_voice', v.name);
        }
      }
      if (pitch) {
        window.voiceAssistant.pitch = parseFloat(pitch.value);
        localStorage.setItem('jarvis_pitch', pitch.value);
      }
      if (rate) {
        window.voiceAssistant.rate = parseFloat(rate.value);
        localStorage.setItem('jarvis_rate', rate.value);
      }

      if (window.jarvisAudio) window.jarvisAudio.playSuccessChime();
      window.voiceAssistant.speak("Voice frequency calibration adjusted to male matrix, sir.");
    }
  }

  // ----------------------------------------------------
  // MODULE 3: DESKTOP AUTOMATION
  // ----------------------------------------------------
  async launchApp(appName) {
    if (window.jarvisAudio) window.jarvisAudio.playBlip();
    if (window.arcReactor) window.arcReactor.setState('executing', `Launching ${appName}...`);

    try {
      const res = await fetch('/api/automation/launch-app', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ app: appName })
      });
      const data = await res.json();
      if (data.success) {
        if (window.arcReactor) window.arcReactor.setState('completed', data.message);
        if (window.voiceAssistant) window.voiceAssistant.speak(data.message);
        if (window.jarvisApp) window.jarvisApp.showAppNotificationBanner(data.app || appName);
        this.loadAutomationLogs();
      } else {
        if (window.arcReactor) window.arcReactor.setState('failed', data.message);
      }
    } catch (e) {
      if (window.arcReactor) window.arcReactor.setState('failed', e.message);
    }
  }

  async openWebsite(target) {
    if (window.jarvisAudio) window.jarvisAudio.playBlip();
    if (window.arcReactor) window.arcReactor.setState('executing', `Navigating to ${target}...`);

    try {
      const res = await fetch('/api/automation/open-website', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target })
      });
      const data = await res.json();
      if (data.success) {
        if (window.arcReactor) window.arcReactor.setState('completed', data.message);
        if (window.voiceAssistant) window.voiceAssistant.speak(data.message);
        if (data.url) {
          const newWin = window.open(data.url, '_blank');
          if (!newWin && window.jarvisApp) {
            window.jarvisApp.showOpenBanner(data.url);
          }
        }
        this.loadAutomationLogs();
      } else {
        if (window.arcReactor) window.arcReactor.setState('failed', data.message);
      }
    } catch (e) {
      if (window.arcReactor) window.arcReactor.setState('failed', e.message);
    }
  }

  async mediaControl(action) {
    if (window.jarvisAudio) window.jarvisAudio.playBlip();
    try {
      const res = await fetch('/api/automation/media-control', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action })
      });
      const data = await res.json();
      if (data.success) {
        if (window.arcReactor) {
          window.arcReactor.setState('completed', data.message);
          setTimeout(() => window.arcReactor.setState('idle'), 2000);
        }
        if (window.jarvisApp) {
          window.jarvisApp.showAppNotificationBanner(`MEDIA: ${data.message}`);
        }
        this.loadAutomationLogs();
      }
    } catch (e) {}
  }

  async runMultiStepMacro(type) {
    let steps = [];
    if (type === 'notepad_note') {
      steps = [
        { type: 'memo' }
      ];
    } else if (type === 'dev_workspace') {
      steps = [
        { type: 'app', target: 'vscode' },
        { type: 'app', target: 'chrome' },
        { type: 'website', target: 'github' }
      ];
      // Open GitHub in new browser tab right away!
      window.open('https://github.com', '_blank');
    } else if (type === 'system_health') {
      steps = [
        { type: 'task', title: 'System Health Audit', description: 'Review system thermals and RAM saturation' },
        { type: 'app', target: 'taskmgr' }
      ];
      // Switch to System Monitor view in J.A.R.V.I.S. so user sees live telemetry immediately!
      if (window.jarvisApp) {
        window.jarvisApp.switchView('system');
      }
    }

    if (window.arcReactor) window.arcReactor.setState('executing', `Executing Multi-Step Routine...`);

    try {
      const res = await fetch('/api/automation/multi-step', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ steps })
      });
      const data = await res.json();
      if (data.success) {
        if (window.arcReactor) window.arcReactor.setState('completed', data.message);
        if (window.voiceAssistant) window.voiceAssistant.speak(data.message);
        if (window.jarvisApp) {
          window.jarvisApp.showAppNotificationBanner(data.message);
        }
        this.loadAutomationLogs();
      } else {
        if (window.arcReactor) window.arcReactor.setState('failed', data.message);
      }
    } catch (e) {
      if (window.arcReactor) window.arcReactor.setState('failed', e.message);
    }
  }

  async loadAutomationLogs() {
    try {
      const res = await fetch('/api/automation/logs');
      if (res.ok) {
        const data = await res.json();
        const tbody = document.getElementById('automation-logs-body');
        if (tbody) {
          tbody.innerHTML = '';
          data.logs.forEach(l => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
              <td>${l.timestamp.split(' ')[1] || l.timestamp}</td>
              <td><strong>${l.command}</strong></td>
              <td><span class="status-badge ${l.status === 'success' ? 'status-completed' : 'status-failed'}">${l.status}</span></td>
              <td><small>${l.details || ''}</small></td>
            `;
            tbody.appendChild(tr);
          });
        }
      }
    } catch (e) {}
  }

  // ----------------------------------------------------
  // MODULE 4: SMART DOCUMENT ASSISTANT
  // ----------------------------------------------------
  async openEditor(editor) {
    if (window.arcReactor) window.arcReactor.setState('executing', `Launching ${editor}...`);
    try {
      const res = await fetch('/api/documents/open-editor', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ editor })
      });
      const data = await res.json();
      if (data.success) {
        if (window.arcReactor) window.arcReactor.setState('completed', data.message);
      }
    } catch (e) {}
  }

  dictateToActiveWindow() {
    const text = prompt("Enter or dictate text to inject into the active desktop application:");
    if (!text) return;
    fetch('/api/documents/dictate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text })
    });
  }

  async generateAiDocumentContent() {
    const topic = prompt("Specify document subject (e.g., 'Project Quantum Shield Architecture'):");
    if (!topic) return;

    if (window.arcReactor) window.arcReactor.setState('thinking', `Drafting document on ${topic}...`);
    const promptMsg = `Write a comprehensive, professional technical document titled "${topic}". Include an Executive Overview, System Architecture, Core Specifications, and Next Steps.`;

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: promptMsg, module: 'documents' })
      });
      const data = await res.json();
      if (data.success) {
        const titleInput = document.getElementById('doc-title-input');
        const contentBox = document.getElementById('doc-content-textarea');
        if (titleInput) titleInput.value = topic;
        if (contentBox) contentBox.value = data.reply;
        if (window.arcReactor) window.arcReactor.setState('completed', 'Document content generated.');
      }
    } catch (e) {}
  }

  async saveDocument() {
    const title = document.getElementById('doc-title-input')?.value || 'JARVIS_Document';
    const content = document.getElementById('doc-content-textarea')?.value || '';
    const fileType = document.getElementById('doc-type-select')?.value || 'docx';

    if (!content.trim()) {
      alert("Please provide or dictate document content.");
      return;
    }

    if (window.arcReactor) window.arcReactor.setState('executing', `Compiling and saving ${fileType.toUpperCase()} to Desktop...`);

    try {
      const res = await fetch('/api/documents/create', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title,
          content,
          file_type: fileType,
          save_to_desktop: true
        })
      });
      const data = await res.json();
      if (data.success) {
        if (window.arcReactor) window.arcReactor.setState('completed', data.message);
        if (window.voiceAssistant) window.voiceAssistant.speak(`Document ${data.filename} has been saved to your Desktop, sir.`);
        this.loadDocumentsList();
      } else {
        if (window.arcReactor) window.arcReactor.setState('failed', data.message);
      }
    } catch (e) {
      if (window.arcReactor) window.arcReactor.setState('failed', e.message);
    }
  }

  async loadDocumentsList() {
    try {
      const res = await fetch('/api/documents/list');
      if (res.ok) {
        const data = await res.json();
        const tbody = document.getElementById('saved-docs-tbody');
        if (tbody) {
          tbody.innerHTML = '';
          data.documents.forEach(d => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
              <td><strong>${d.filename}</strong></td>
              <td>${d.filetype.toUpperCase()}</td>
              <td>${d.created_at || '--'}</td>
              <td>
                <button class="hud-btn" style="padding:3px 8px; font-size:0.7rem;" onclick="window.jarvisModules.openDocumentFile('${d.filepath.replace(/\\/g, '\\\\')}')">Open</button>
                <a class="hud-btn" style="padding:3px 8px; font-size:0.7rem;" href="/download/${d.filename}" target="_blank">Download</a>
              </td>
            `;
            tbody.appendChild(tr);
          });
        }
      }
    } catch (e) {}
  }

  async openDocumentFile(filepath) {
    try {
      const res = await fetch('/api/documents/open', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filepath })
      });
      const data = await res.json();
      if (data.success && window.arcReactor) {
        window.arcReactor.setState('completed', data.message);
      }
    } catch (e) {}
  }

  // ----------------------------------------------------
  // MODULE 5: MISTAKE DETECTIVE (CODING ASSISTANT)
  // ----------------------------------------------------
  loadCodeSample(lang) {
    const editor = document.getElementById('code-editor-input');
    if (!editor) return;

    const samples = {
      python: `# Python calculation routine with logical & syntax bugs
def calculate_trajectory(velocity, angle)
    if velocity = 0:
        return 0
    trajectories = []
    for i in range(10)
        trajectories.append(velocity * angle / (i))
    return trajectories

print(calculate_trajectory(100, 45))`,
      c: `#include <stdio.h>

int main() {
    int* ptr = (int*)malloc(10 * sizeof(int));
    int x = 5
    if (x = 10) {
        printf("Value is ten\\n")
    }
    return 0;
}`,
      cpp: `#include <iostream>

int main() {
    int numbers[] = {1, 2, 3, 4, 5};
    int* arr = new int[50];
    
    for (int i = 0; i <= 5; i++) {
        std::cout << numbers[i] << std::endl
    }
    return 0;
}`,
      java: `public class TestProgram {
    public void main(String args) {
        int count = 0
        if (count = 0) {
            System.out.println("Zero count detected")
        }
    }
}`
    };

    editor.value = samples[lang] || samples.python;
  }

  async diagnoseCode() {
    const code = document.getElementById('code-editor-input')?.value || '';
    const lang = document.getElementById('code-lang-select')?.value || 'python';

    if (!code.trim()) {
      alert("Please provide code to inspect.");
      return;
    }

    if (window.jarvisAudio) window.jarvisAudio.playBlip();
    if (window.arcReactor) window.arcReactor.setState('thinking', `Auditing ${lang.toUpperCase()} code structure...`);

    try {
      const res = await fetch('/api/coding/diagnose', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code, language: lang })
      });
      const data = await res.json();
      if (data.success) {
        this.renderCodeDiagnostics(data);
        if (data.has_errors) {
          if (window.arcReactor) window.arcReactor.setState('failed', data.error_summary);
          if (window.voiceAssistant) window.voiceAssistant.speak(`Errors detected in your ${lang} script, sir.`);
        } else {
          if (window.arcReactor) window.arcReactor.setState('completed', 'Clean code audit. No errors detected.');
          if (window.voiceAssistant) window.voiceAssistant.speak("Code audit complete. All syntactic standards verified.");
        }
      }
    } catch (e) {
      if (window.arcReactor) window.arcReactor.setState('failed', e.message);
    }
  }

  renderCodeDiagnostics(data) {
    const container = document.getElementById('code-diagnostics-results');
    if (!container) return;

    container.innerHTML = '';

    // Summary Card
    const summaryCard = document.createElement('div');
    summaryCard.className = 'hud-card';
    summaryCard.innerHTML = `
      <div class="card-title">Audit Overview (${data.source})</div>
      <p style="margin-bottom:8px;">${data.error_summary}</p>
      <div style="font-size:0.8rem; color:var(--text-muted);">
        Status: <strong style="color:${data.has_errors ? 'var(--accent-red)' : 'var(--accent-green)'}">
          ${data.has_errors ? 'ISSUES DETECTED' : 'VALIDATED'}
        </strong> | Language: <strong>${data.language.toUpperCase()}</strong>
      </div>
    `;
    container.appendChild(summaryCard);

    // Errors List
    if (data.errors && data.errors.length > 0) {
      const errHeader = document.createElement('h4');
      errHeader.style.color = 'var(--accent-red)';
      errHeader.style.margin = '10px 0 4px';
      errHeader.textContent = `Identified Discrepancies (${data.errors.length})`;
      container.appendChild(errHeader);

      data.errors.forEach(err => {
        const card = document.createElement('div');
        card.className = `error-card ${err.severity === 'MEDIUM' ? 'warning' : ''}`;
        card.innerHTML = `
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <span class="error-severity-badge error-severity-${err.severity}">${err.severity}</span>
            <span style="font-size:0.75rem; color:var(--text-muted);">Line ${err.line || '?'}${err.column ? `:${err.column}` : ''}</span>
          </div>
          <div style="font-weight:600; font-size:0.9rem;">${err.description}</div>
          <div style="font-size:0.82rem; color:var(--cyan-bright);">Fix: ${err.suggestion}</div>
        `;
        container.appendChild(card);
      });
    }

    // Corrected Code
    if (data.corrected_code) {
      const corrCard = document.createElement('div');
      corrCard.className = 'hud-card';
      corrCard.style.marginTop = '10px';
      corrCard.innerHTML = `
        <div class="card-title" style="color:var(--accent-green)">
          <span>Corrected Code</span>
          <button class="hud-btn" style="padding:3px 8px; font-size:0.7rem;" onclick="navigator.clipboard.writeText(document.getElementById('corrected-code-block').innerText); alert('Code copied to clipboard!');">Copy</button>
        </div>
        <pre class="code-diff-box" id="corrected-code-block"><code>${data.corrected_code}</code></pre>
      `;
      container.appendChild(corrCard);
    }

    // Line-by-Line Breakdown
    if (data.line_by_line_explanation) {
      const lineDetails = document.createElement('details');
      lineDetails.style.marginTop = '10px';
      lineDetails.innerHTML = `
        <summary style="font-family:var(--font-hud); color:var(--cyan-core); cursor:pointer; padding:6px 0;">Line-by-Line Technical Analysis</summary>
        <div style="font-size:0.82rem; display:flex; flex-direction:column; gap:6px; margin-top:8px;">
          ${Object.entries(data.line_by_line_explanation).map(([line, exp]) => `
            <div><strong style="color:var(--cyan-bright)">Line ${line}:</strong> ${exp}</div>
          `).join('')}
        </div>
      `;
      container.appendChild(lineDetails);
    }
  }

  // ----------------------------------------------------
  // MODULE 6: PDF ASSISTANT
  // ----------------------------------------------------
  async uploadPdfFile(file) {
    if (!file || !file.name.toLowerCase().endsWith('.pdf')) {
      alert("Please upload a valid .pdf file.");
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    if (window.arcReactor) window.arcReactor.setState('executing', `Parsing PDF '${file.name}'...`);

    try {
      const res = await fetch('/api/pdf/upload', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      if (data.success) {
        this.currentPdfId = data.doc_id;
        document.getElementById('pdf-file-info').innerHTML = `
          <strong>${data.metadata.filename}</strong><br/>
          <small>${data.metadata.num_pages} Pages | ${data.metadata.word_count} Words</small>
        `;
        if (window.arcReactor) window.arcReactor.setState('completed', data.message);
        this.summarizeCurrentPdf();
      } else {
        if (window.arcReactor) window.arcReactor.setState('failed', data.detail || 'PDF Upload failed.');
      }
    } catch (e) {
      if (window.arcReactor) window.arcReactor.setState('failed', e.message);
    }
  }

  async summarizeCurrentPdf() {
    if (!this.currentPdfId) return;
    const resultBox = document.getElementById('pdf-results-box');
    resultBox.innerHTML = '<p style="color:var(--text-muted)">Generating executive summary...</p>';
    if (window.arcReactor) window.arcReactor.setState('thinking', 'Synthesizing PDF overview...');

    try {
      const res = await fetch('/api/pdf/summarize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ doc_id: this.currentPdfId })
      });
      const data = await res.json();
      if (data.success) {
        resultBox.innerHTML = this.renderMarkdown(data.summary);
        if (window.arcReactor) window.arcReactor.setState('completed', 'PDF Summary compiled.');
      }
    } catch (e) {}
  }

  async askPdfQuestion() {
    const q = document.getElementById('pdf-question-input')?.value.trim();
    if (!this.currentPdfId || !q) return;

    const resultBox = document.getElementById('pdf-results-box');
    resultBox.innerHTML = `<p style="color:var(--text-muted)">Consulting document context for: "${q}"...</p>`;
    if (window.arcReactor) window.arcReactor.setState('thinking', 'Scanning pages for query matches...');

    try {
      const res = await fetch('/api/pdf/qa', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ doc_id: this.currentPdfId, question: q })
      });
      const data = await res.json();
      if (data.success) {
        resultBox.innerHTML = `
          <div style="margin-bottom:12px; font-weight:600; color:var(--cyan-bright);">Q: ${q}</div>
          <div>${this.renderMarkdown(data.answer)}</div>
          <div style="font-size:0.75rem; color:var(--text-muted); margin-top:10px;">Sources Cited: Pages ${data.cited_pages.join(', ')}</div>
        `;
        if (window.arcReactor) window.arcReactor.setState('idle');
      }
    } catch (e) {}
  }

  async extractPdfPoints() {
    if (!this.currentPdfId) return;
    const resultBox = document.getElementById('pdf-results-box');
    resultBox.innerHTML = '<p style="color:var(--text-muted)">Extracting key bullet points & metrics...</p>';

    try {
      const res = await fetch('/api/pdf/extract-points', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ doc_id: this.currentPdfId })
      });
      const data = await res.json();
      if (data.success) {
        resultBox.innerHTML = this.renderMarkdown(data.points);
      }
    } catch (e) {}
  }

  async generatePdfNotes() {
    if (!this.currentPdfId) return;
    const resultBox = document.getElementById('pdf-results-box');
    resultBox.innerHTML = '<p style="color:var(--text-muted)">Structuring revision notes and study cards...</p>';

    try {
      const res = await fetch('/api/pdf/generate-notes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ doc_id: this.currentPdfId })
      });
      const data = await res.json();
      if (data.success) {
        resultBox.innerHTML = this.renderMarkdown(data.notes);
      }
    } catch (e) {}
  }

  // ----------------------------------------------------
  // MODULE 7: TASK MANAGER & REMINDERS
  // ----------------------------------------------------
  async createTask() {
    const title = document.getElementById('task-title-input')?.value.trim();
    const desc = document.getElementById('task-desc-input')?.value.trim();
    const priority = document.getElementById('task-priority-select')?.value || 'Medium';
    const category = document.getElementById('task-category-select')?.value || 'General';
    const dueDate = document.getElementById('task-due-date')?.value || '';
    const dueTime = document.getElementById('task-due-time')?.value || '';
    const reminder = document.getElementById('task-reminder-checkbox')?.checked || false;

    if (!title) {
      alert("Please provide a task title.");
      return;
    }

    try {
      const res = await fetch('/api/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title,
          description: desc,
          priority,
          category,
          due_date: dueDate,
          due_time: dueTime,
          reminder_set: reminder
        })
      });
      const data = await res.json();
      if (data.success) {
        // Clear form
        document.getElementById('task-title-input').value = '';
        document.getElementById('task-desc-input').value = '';
        if (window.jarvisAudio) window.jarvisAudio.playSuccessChime();
        this.loadTasks();
      }
    } catch (e) {}
  }

  async loadTasks(filter = 'all') {
    try {
      const url = filter === 'all' ? '/api/tasks' : `/api/tasks?status=${filter}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        const container = document.getElementById('tasks-list-container');
        if (container) {
          container.innerHTML = '';
          if (data.tasks.length === 0) {
            container.innerHTML = '<p style="color:var(--text-muted); padding:16px;">No tasks logged for this status.</p>';
            return;
          }
          data.tasks.forEach(t => {
            const card = document.createElement('div');
            card.className = `task-card ${t.completed ? 'completed' : ''}`;
            card.innerHTML = `
              <input type="checkbox" class="task-checkbox" ${t.completed ? 'checked' : ''} onchange="window.jarvisModules.toggleTask(${t.id})"/>
              <div class="task-content">
                <div class="task-title">${t.title}</div>
                ${t.description ? `<div style="font-size:0.85rem; color:var(--text-muted); margin-bottom:4px;">${t.description}</div>` : ''}
                <div class="task-meta">
                  <span class="priority-badge priority-${t.priority}">${t.priority}</span>
                  <span>📁 ${t.category}</span>
                  ${t.due_date ? `<span>📅 ${t.due_date} ${t.due_time || ''}</span>` : ''}
                  ${t.reminder_set ? `<span>⏰ Reminder On</span>` : ''}
                </div>
              </div>
              <button class="hud-btn hud-btn-danger" style="padding:4px 8px; font-size:0.7rem;" onclick="window.jarvisModules.deleteTask(${t.id})">✕</button>
            `;
            container.appendChild(card);
          });
        }
      }
    } catch (e) {}
  }

  async toggleTask(taskId) {
    try {
      await fetch(`/api/tasks/${taskId}/toggle`, { method: 'PUT' });
      this.loadTasks();
    } catch (e) {}
  }

  async deleteTask(taskId) {
    try {
      await fetch(`/api/tasks/${taskId}`, { method: 'DELETE' });
      this.loadTasks();
    } catch (e) {}
  }
}

window.jarvisModules = new JarvisModules();
