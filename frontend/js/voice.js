// ========================================================
// J.A.R.V.I.S. BULLETPROOF VOICE ENGINE (v4.3)
// - Silent Continuous Ear (ZERO repetitive beeping)
// - Native SpeechSynthesis State Sync (Prevents any lockup)
// - Real-time Interim Voice Stream with 700ms Silence Debounce
// - Punctuation-Agnostic Wake Phrase Detection ("Hey, Jarvis." -> Instant Greeting)
// - Deep Male Vocal Matrix (David, George, UK Male)
// ========================================================

class VoiceAssistant {
  constructor() {
    this.recognition = null;
    this.isListening = false;
    this.continuousMode = true;
    this.manualStop = false;
    this.isSpeaking = false;
    this.synthesis = window.speechSynthesis;
    this.voices = [];
    this.selectedVoice = null;
    
    // Deep, calm, masculine Paul Bettany / JARVIS acoustic parameters
    this.pitch = parseFloat(localStorage.getItem('jarvis_pitch')) || 0.72;
    this.rate = parseFloat(localStorage.getItem('jarvis_rate')) || 0.94;
    
    this.currentUtterance = null;
    this.speakingSafetyTimer = null;
    this.voicePollTimer = null;
    this.watchdogTimer = null;
    this.interimDebounceTimer = null;
    this.lastProcessedText = '';
    this.lastProcessedTime = 0;

    // Purge any stored female voice from localStorage
    const saved = localStorage.getItem('jarvis_preferred_voice');
    if (saved && (this.isFemaleVoice(saved) || !this.isMaleVoice(saved))) {
      localStorage.removeItem('jarvis_preferred_voice');
    }

    this.initVoices();
    this.initRecognition();
    this.startWatchdog();
  }

  isFemaleVoice(name) {
    if (!name) return false;
    const lower = name.toLowerCase();
    const femaleKeywords = [
      'female', 'zira', 'hazel', 'susan', 'jenny', 'aria', 'eva', 
      'samantha', 'victoria', 'karen', 'catherine', 'linda', 'mary',
      'emma', 'stephanie', 'amy', 'joanna', 'salli', 'ivy', 'kendra',
      'heera', 'priya', 'kalpana', 'neerja', 'ana', 'steffi', 'monica',
      'sonia', 'julie', 'alva', 'fiona', 'veena', 'alice', 'clara',
      'michelle', 'ayumi', 'haruka', 'yating', 'huihui', 'yaoyao',
      'google us english'
    ];
    return femaleKeywords.some(f => lower.includes(f));
  }

  isMaleVoice(name) {
    if (!name) return false;
    const lower = name.toLowerCase();
    if (this.isFemaleVoice(lower)) return false;

    const maleKeywords = [
      'google uk english male',
      'microsoft david',
      'david',
      'microsoft george',
      'george',
      'microsoft mark',
      'mark',
      'microsoft guy',
      'guy',
      'microsoft ryan',
      'ryan',
      'microsoft oliver',
      'oliver',
      'microsoft ravi',
      'ravi',
      'richard',
      'brian',
      'daniel',
      'arthur',
      'paul',
      'james',
      'male'
    ];
    return maleKeywords.some(m => lower.includes(m));
  }

  resolveBestMaleVoice() {
    if (!this.voices || this.voices.length === 0) return null;

    const savedName = localStorage.getItem('jarvis_preferred_voice');
    if (savedName && this.isMaleVoice(savedName)) {
      const match = this.voices.find(v => v.name === savedName);
      if (match) return match;
    }

    const priorityNames = [
      'google uk english male',
      'microsoft george',
      'george',
      'microsoft david',
      'david',
      'microsoft mark',
      'mark',
      'microsoft guy',
      'microsoft ryan',
      'microsoft oliver',
      'richard',
      'daniel'
    ];

    for (const p of priorityNames) {
      const found = this.voices.find(v => 
        v.name.toLowerCase().includes(p) && !this.isFemaleVoice(v.name)
      );
      if (found) return found;
    }

    const maleEn = this.voices.find(v => 
      v.lang.startsWith('en') && 
      v.name.toLowerCase().includes('male') && 
      !this.isFemaleVoice(v.name)
    );
    if (maleEn) return maleEn;

    const nonFemaleEn = this.voices.find(v => 
      v.lang.startsWith('en') && 
      !this.isFemaleVoice(v.name)
    );
    if (nonFemaleEn) return nonFemaleEn;

    const strictlyNonFemale = this.voices.filter(v => !this.isFemaleVoice(v.name));
    if (strictlyNonFemale.length > 0) return strictlyNonFemale[0];

    return this.voices[0];
  }

  initVoices() {
    const scan = () => {
      this.voices = this.synthesis.getVoices() || [];
      if (this.voices.length > 0) {
        this.selectedVoice = this.resolveBestMaleVoice();
        console.log("🔊 [J.A.R.V.I.S.] Vocal Matrix Selected:", this.selectedVoice ? this.selectedVoice.name : "System Default");
        this.populateVoiceSelect();
        this.updateVoiceBadge();
        if (this.voicePollTimer) {
          clearInterval(this.voicePollTimer);
          this.voicePollTimer = null;
        }
      }
    };

    scan();

    if (this.synthesis.onvoiceschanged !== undefined) {
      this.synthesis.onvoiceschanged = scan;
    }

    this.voicePollTimer = setInterval(scan, 250);
    setTimeout(() => {
      if (this.voicePollTimer) clearInterval(this.voicePollTimer);
    }, 6000);
  }

  populateVoiceSelect() {
    const sel = document.getElementById('voice-select');
    if (!sel || !this.voices || this.voices.length === 0) return;
    sel.innerHTML = '';

    const males = this.voices.filter(v => !this.isFemaleVoice(v.name));
    const females = this.voices.filter(v => this.isFemaleVoice(v.name));

    males.forEach(v => {
      const opt = document.createElement('option');
      opt.value = v.name;
      opt.textContent = `👨 ${v.name} (${v.lang}) — [JARVIS Male]`;
      if (this.selectedVoice && this.selectedVoice.name === v.name) {
        opt.selected = true;
      }
      sel.appendChild(opt);
    });

    females.forEach(v => {
      const opt = document.createElement('option');
      opt.value = v.name;
      opt.textContent = `👩 ${v.name} (${v.lang}) [Female Voice]`;
      if (this.selectedVoice && this.selectedVoice.name === v.name) {
        opt.selected = true;
      }
      sel.appendChild(opt);
    });

    const pitchSlider = document.getElementById('voice-pitch-slider');
    const rateSlider = document.getElementById('voice-rate-slider');
    const pitchDisp = document.getElementById('pitch-display');
    const rateDisp = document.getElementById('rate-display');

    if (pitchSlider) pitchSlider.value = this.pitch;
    if (rateSlider) rateSlider.value = this.rate;
    if (pitchDisp) pitchDisp.textContent = this.pitch;
    if (rateDisp) rateDisp.textContent = this.rate;

    sel.onchange = () => {
      const picked = this.voices.find(v => v.name === sel.value);
      if (picked) {
        this.selectedVoice = picked;
        localStorage.setItem('jarvis_preferred_voice', picked.name);
        this.updateVoiceBadge();
        this.speak("J.A.R.V.I.S. vocal matrix calibrated, sir.");
      }
    };
  }

  updateVoiceBadge() {
    const badge = document.getElementById('hdr-voice-badge');
    if (badge && this.selectedVoice) {
      const shortName = this.selectedVoice.name.replace(/Microsoft |Google | Desktop/g, '');
      badge.textContent = `👨 J.A.R.V.I.S.: ${shortName}`;
      badge.style.color = '#00f0ff';
    }
  }

  cleanPunctuation(str) {
    if (!str) return '';
    return str.toLowerCase()
      .replace(/[^a-z0-9\s]/g, '')
      .replace(/\s+/g, ' ')
      .trim();
  }

  initRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      console.warn("Speech recognition not supported in this browser.");
      return;
    }

    this.recognition = new SpeechRecognition();
    this.recognition.continuous = true;
    this.recognition.interimResults = true;
    this.recognition.lang = 'en-US';

    this.recognition.onstart = () => {
      this.isListening = true;
      this.updateMicUi(true);
      if (window.arcReactor && window.arcReactor.currentState !== 'speaking') {
        window.arcReactor.setState('listening', 'Audio sensors active. Say "Hey Jarvis" or command...');
      }
    };

    this.recognition.onresult = (event) => {
      // True hardware check: if browser is physically speaking, skip to prevent feedback
      const browserSpeaking = window.speechSynthesis && window.speechSynthesis.speaking;
      if (browserSpeaking) {
        this.isSpeaking = true;
        return;
      } else {
        this.isSpeaking = false;
      }

      let interim = '';
      let finalChunk = '';

      for (let i = event.resultIndex; i < event.results.length; ++i) {
        const text = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalChunk += text;
        } else {
          interim += text;
        }
      }

      const activeText = (finalChunk || interim).trim();
      if (activeText && window.arcReactor && window.arcReactor.currentState !== 'speaking') {
        window.arcReactor.updateBubble(`🎙️ "${activeText}"`);
      }

      const cmdInput = document.getElementById('global-command-input');
      if (cmdInput && activeText) {
        cmdInput.value = activeText;
      }

      // Reset interim debounce timer
      if (this.interimDebounceTimer) {
        clearTimeout(this.interimDebounceTimer);
        this.interimDebounceTimer = null;
      }

      // 1. Process immediately if Chrome marked final
      if (finalChunk.trim()) {
        this.processFinalTranscript(finalChunk.trim());
      } 
      // 2. OR process interim on pause
      else if (interim.trim()) {
        const cleanInterim = this.cleanPunctuation(interim);
        const wakePhrases = ["jarvis", "hey jarvis", "hello jarvis", "hi jarvis", "ok jarvis"];
        if (wakePhrases.includes(cleanInterim)) {
          this.processFinalTranscript(interim.trim());
        } else {
          this.interimDebounceTimer = setTimeout(() => {
            const stillSpeaking = window.speechSynthesis && window.speechSynthesis.speaking;
            if (interim.trim() && !stillSpeaking) {
              this.processFinalTranscript(interim.trim());
            }
          }, 700);
        }
      }
    };

    this.recognition.onerror = (event) => {
      if (event.error === 'not-allowed') {
        console.warn('Microphone permission blocked.');
        this.continuousMode = false;
        this.updateContinuousButton(false);
        if (window.jarvisApp) {
          window.jarvisApp.showAppNotificationBanner("⚠️ MICROPHONE ACCESS BLOCKED: Click the camera/mic icon in Chrome URL bar to Allow.");
        }
      }
    };

    this.recognition.onend = () => {
      this.isListening = false;
      this.updateMicUi(false);

      if (this.continuousMode && !this.manualStop) {
        this.scheduleEarRestart();
      }
    };
  }

  processFinalTranscript(rawText) {
    const text = rawText.trim();
    if (!text) return;

    const now = Date.now();
    if (text === this.lastProcessedText && (now - this.lastProcessedTime) < 800) {
      return;
    }
    this.lastProcessedText = text;
    this.lastProcessedTime = now;
    this.handleTranscript(text);
  }

  scheduleEarRestart() {
    if (this.manualStop) return;

    const attempt = () => {
      if (this.manualStop) return;
      const browserBusy = window.speechSynthesis && window.speechSynthesis.speaking;
      if (browserBusy) {
        setTimeout(attempt, 250);
        return;
      }

      if (!this.isListening && this.recognition) {
        try {
          this.recognition.start();
          this.isListening = true;
          this.updateMicUi(true);
        } catch(err) {
          setTimeout(attempt, 350);
        }
      }
    };

    setTimeout(attempt, 150);
  }

  startWatchdog() {
    if (this.watchdogTimer) clearInterval(this.watchdogTimer);
    this.watchdogTimer = setInterval(() => {
      if (this.continuousMode && !this.manualStop) {
        const synthBusy = window.speechSynthesis && window.speechSynthesis.speaking;
        if (!synthBusy && !this.isListening && this.recognition) {
          try {
            this.recognition.start();
            this.isListening = true;
            this.updateMicUi(true);
          } catch(e) {}
        }
      }
    }, 2000);
  }

  startContinuousListening() {
    this.continuousMode = true;
    this.manualStop = false;
    this.updateContinuousButton(true);
    if (!this.isListening && this.recognition) {
      try {
        this.recognition.start();
      } catch(e) {}
    }
  }

  toggleContinuousMode() {
    this.continuousMode = !this.continuousMode;
    this.updateContinuousButton(this.continuousMode);

    if (this.continuousMode) {
      this.manualStop = false;
      this.startContinuousListening();
      this.speak("Continuous audio sensors active, sir. Say 'Hey Jarvis' at any time.");
    } else {
      this.manualStop = true;
      this.stopListening();
    }
    return this.continuousMode;
  }

  updateContinuousButton(active) {
    const btn = document.getElementById('continuous-mic-toggle');
    if (btn) {
      if (active) {
        btn.classList.add('hud-btn-primary');
        btn.style.borderColor = '#00ff88';
        btn.style.boxShadow = '0 0 20px rgba(0,255,136,0.5)';
        btn.innerHTML = '🟢 CONTINUOUS EAR: ACTIVE (Say "Hey Jarvis")';
      } else {
        btn.classList.remove('hud-btn-primary');
        btn.style.borderColor = '';
        btn.style.boxShadow = '';
        btn.innerHTML = '⚪ CONTINUOUS EAR: PAUSED (Click to Activate)';
      }
    }
  }

  toggleListening() {
    if (!this.recognition) {
      alert("Speech recognition requires Google Chrome or Microsoft Edge.");
      return;
    }

    if (this.isListening) {
      this.manualStop = true;
      this.continuousMode = false;
      this.stopListening();
      this.updateContinuousButton(false);
    } else {
      this.manualStop = false;
      this.continuousMode = true;
      this.stopSpeaking();
      try {
        this.recognition.start();
        this.updateContinuousButton(true);
      } catch (e) {
        this.stopListening();
      }
    }
  }

  stopListening() {
    if (this.recognition && this.isListening) {
      this.recognition.stop();
      this.isListening = false;
      this.updateMicUi(false);
    }
  }

  updateMicUi(listening) {
    const micBtns = document.querySelectorAll('.mic-btn, .mic-trigger-btn');
    micBtns.forEach(btn => {
      if (listening) {
        btn.classList.add('listening');
      } else {
        btn.classList.remove('listening');
      }
    });
  }

  handleTranscript(transcript) {
    if (!transcript || !transcript.trim()) return;

    const clean = this.cleanPunctuation(transcript);

    // Pure wake phrases trigger immediate verbal greeting
    const pureWakeWords = [
      "jarvis", "hey jarvis", "hello jarvis", "hi jarvis", "ok jarvis", 
      "wake up jarvis", "wake up", "are you there jarvis", "can you hear me jarvis", "you there jarvis"
    ];

    if (pureWakeWords.includes(clean)) {
      if (window.arcReactor) {
        window.arcReactor.setState('listening', 'At your service, sir. State your command.');
      }
      const greetings = [
        "At your service, sir. What can I do for you?",
        "Online and listening, sir. All protocols operational.",
        "Yes, sir? State your command."
      ];
      const pick = greetings[Math.floor(Math.random() * greetings.length)];
      this.speak(pick);
      return;
    }

    // Pass to App Coordinator for complete execution
    if (window.jarvisApp) {
      window.jarvisApp.executeCommand(transcript, true);
    }
  }

  speak(text, onComplete = null) {
    if (!this.synthesis) return;
    this.stopSpeaking();

    if (!this.selectedVoice || this.isFemaleVoice(this.selectedVoice.name)) {
      this.selectedVoice = this.resolveBestMaleVoice();
    }

    let cleanText = text
      .replace(/```[\s\S]*?```/g, "Code block omitted from audio.")
      .replace(/`([^`]+)`/g, "$1")
      .replace(/[\*\_#]/g, "")
      .replace(/\[([^\]]+)\]\([^\)]+\)/g, "$1")
      .replace(/https?:\/\/\S+/g, "link")
      .trim();

    if (!cleanText) return;

    const utterance = new SpeechSynthesisUtterance(cleanText);
    
    // Pin to global window to defeat Chromium V8 garbage-collection bug
    window._jarvisUtterance = utterance;
    this.currentUtterance = utterance;

    if (this.selectedVoice) {
      utterance.voice = this.selectedVoice;
    }

    utterance.pitch = this.pitch;
    utterance.rate = this.rate;

    utterance.onstart = () => {
      this.isSpeaking = true;
      if (window.arcReactor) {
        window.arcReactor.setState('speaking', cleanText);
      }
      this.updateSpeechUi(true);

      const maxDuration = Math.max(2500, (cleanText.length / 8) * 1000 + 2000);
      if (this.speakingSafetyTimer) clearTimeout(this.speakingSafetyTimer);
      this.speakingSafetyTimer = setTimeout(() => {
        this.isSpeaking = false;
        this.updateSpeechUi(false);
        if (window.arcReactor && window.arcReactor.currentState === 'speaking') {
          window.arcReactor.setState('idle', 'Protocols standing by.');
        }
        this.scheduleEarRestart();
      }, maxDuration);
    };

    const cleanup = () => {
      if (this.speakingSafetyTimer) {
        clearTimeout(this.speakingSafetyTimer);
        this.speakingSafetyTimer = null;
      }
      this.isSpeaking = false;
      this.updateSpeechUi(false);
      window._jarvisUtterance = null;
      if (window.arcReactor && window.arcReactor.currentState === 'speaking') {
        window.arcReactor.setState('idle', 'Protocols standing by.');
      }
      this.scheduleEarRestart();
      if (onComplete) onComplete();
    };

    utterance.onend = cleanup;
    utterance.onerror = cleanup;

    this.synthesis.speak(utterance);
  }

  pauseSpeaking() {
    if (this.synthesis && this.synthesis.speaking) {
      this.synthesis.pause();
    }
  }

  resumeSpeaking() {
    if (this.synthesis && this.synthesis.paused) {
      this.synthesis.resume();
    }
  }

  stopSpeaking() {
    if (this.synthesis) {
      this.synthesis.cancel();
      if (this.speakingSafetyTimer) {
        clearTimeout(this.speakingSafetyTimer);
        this.speakingSafetyTimer = null;
      }
      this.isSpeaking = false;
      this.updateSpeechUi(false);
      window._jarvisUtterance = null;
      if (window.arcReactor && window.arcReactor.currentState === 'speaking') {
        window.arcReactor.setState('idle');
      }
    }
  }

  updateSpeechUi(speaking) {
    const pauseBtn = document.getElementById('voice-pause-btn');
    const stopBtn = document.getElementById('voice-stop-btn');
    if (pauseBtn) pauseBtn.disabled = !speaking;
    if (stopBtn) stopBtn.disabled = !speaking;
  }
}

window.voiceAssistant = new VoiceAssistant();
