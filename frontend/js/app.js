// ========================================================
// J.A.R.V.I.S. MAIN APPLICATION COORDINATOR
// ========================================================

class JarvisApp {
  constructor() {
    this.currentView = 'dashboard';
    this.initClock();
    this.initNavigation();
    this.initCommandDock();
    this.initSettingsModal();
    this.bootSystem();
  }

  bootSystem() {
    // Instantiate components
    window.arcReactor = new ArcReactor();
    window.telemetryMonitor = new TelemetryMonitor();

    // Initial data load
    if (window.jarvisModules) {
      window.jarvisModules.loadAutomationLogs();
      window.jarvisModules.loadDocumentsList();
      window.jarvisModules.loadTasks();
      window.jarvisModules.loadChatHistory();
    }

    // Auto-start continuous ear on first user interaction (required by browser policy)
    const unlockEar = () => {
      if (window.voiceAssistant && !window.voiceAssistant.isListening) {
        window.voiceAssistant.startContinuousListening();
        window.voiceAssistant.updateContinuousButton(true);
        console.log("🟢 [J.A.R.V.I.S.] Continuous ear activated.");
      }
    };
    // Unlock on first click OR key press
    document.addEventListener('click', unlockEar, { once: true });
    document.addEventListener('keydown', unlockEar, { once: true });

    // Play startup sequence
    setTimeout(() => {
      if (window.jarvisAudio) window.jarvisAudio.playReactorStartup();
      if (window.arcReactor) {
        window.arcReactor.setState('idle', 'J.A.R.V.I.S. Mark IV operational. Click anywhere to activate voice ear.');
      }
    }, 500);
  }

  initClock() {
    const clockEl = document.getElementById('hud-live-clock');
    const updateTime = () => {
      if (!clockEl) return;
      const now = new Date();
      const timeStr = now.toLocaleTimeString('en-US', { hour12: false });
      const dateStr = now.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: '2-digit' }).toUpperCase();
      clockEl.innerHTML = `${dateStr} // <span style="color:var(--cyan-bright)">${timeStr}</span>`;
    };
    updateTime();
    setInterval(updateTime, 1000);
  }

  initNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
      item.onclick = (e) => {
        e.preventDefault();
        const targetView = item.getAttribute('data-view');
        this.switchView(targetView);
      };
    });
  }

  switchView(viewName) {
    if (!viewName) return;
    this.currentView = viewName;

    // Update Sidebar active state
    document.querySelectorAll('.nav-item').forEach(item => {
      if (item.getAttribute('data-view') === viewName) {
        item.classList.add('active');
      } else {
        item.classList.remove('active');
      }
    });

    // Update Pages
    document.querySelectorAll('.view-page').forEach(page => {
      if (page.id === `view-${viewName}`) {
        page.classList.add('active');
      } else {
        page.classList.remove('active');
      }
    });

    if (window.jarvisAudio) window.jarvisAudio.playBlip();

    // Module-specific view triggers
    if (viewName === 'documents' && window.jarvisModules) {
      window.jarvisModules.loadDocumentsList();
    } else if (viewName === 'tasks' && window.jarvisModules) {
      window.jarvisModules.loadTasks();
    } else if (viewName === 'automation' && window.jarvisModules) {
      window.jarvisModules.loadAutomationLogs();
    }
  }

  initCommandDock() {
    const micBtn = document.getElementById('global-mic-btn');
    const sendBtn = document.getElementById('global-command-send');
    const input = document.getElementById('global-command-input');

    if (micBtn) {
      micBtn.onclick = () => {
        if (window.voiceAssistant) {
          window.voiceAssistant.toggleListening();
        }
      };
    }

    if (sendBtn && input) {
      sendBtn.onclick = () => this.handleDockSubmit();
      input.onkeydown = (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          this.handleDockSubmit();
        }
      };
    }
  }

  handleDockSubmit() {
    const input = document.getElementById('global-command-input');
    if (!input) return;
    const cmd = input.value.trim();
    if (!cmd) return;
    input.value = '';
    this.executeCommand(cmd, false);
  }

  async executeCommand(commandText, viaVoice = false) {
    if (window.jarvisAudio) window.jarvisAudio.playBlip();
    if (window.arcReactor) {
      window.arcReactor.setState('thinking', `Processing: "${commandText}"`);
    }

    try {
      const res = await fetch('/api/voice/process-command', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript: commandText })
      });
      const data = await res.json();

      if (data.success) {
        const responseText = data.response_text;
        if (window.arcReactor) {
          window.arcReactor.setState('completed', responseText);
        }

        // NOTE: Backend already opens the browser for website/YouTube/search actions.
        // Frontend does NOT call window.open() again to avoid duplicate tabs.
        // We only show a notification banner so the user knows what was opened.
        if (['open_website', 'youtube_search', 'google_search'].includes(data.action_executed)) {
          const targetUrl = (data.data && data.data.url) ? data.data.url : null;
          if (targetUrl) {
            this.showAppNotificationBanner(`Opening: ${targetUrl.length > 50 ? targetUrl.slice(0, 50) + '...' : targetUrl}`);
          }
        }

        // Media feedback banner
        if (['media', 'play_music'].includes(data.action_executed)) {
          this.showAppNotificationBanner(`MEDIA: ${responseText}`);
        }

        // Desktop App Launch Feedback — just notify, backend already launched it
        if (data.action_executed === 'app_launch') {
          const appName = (data.data && data.data.app) ? data.data.app : 'Application';
          this.showAppNotificationBanner(`Launched: ${appName}`);
        }

        // Vocalize response if via voice or user preference
        if (viaVoice && window.voiceAssistant) {
          window.voiceAssistant.speak(responseText);
        }

        // If it resulted in AI Chat, also post to chat history
        if (data.action_executed === 'ai_chat' && window.jarvisModules) {
          window.jarvisModules.appendChatBubble('user', commandText);
          window.jarvisModules.appendChatBubble('model', responseText);
        }

        // Refresh automation logs
        if (window.jarvisModules) {
          window.jarvisModules.loadAutomationLogs();
        }
      } else {
        if (window.arcReactor) {
          window.arcReactor.setState('failed', data.response_text || 'Command execution failed.');
        }
      }
    } catch (e) {
      if (window.arcReactor) {
        window.arcReactor.setState('failed', `Network error: ${e.message}`);
      }
    }
  }

  showOpenBanner(url) {
    // Remove any existing banner
    const old = document.getElementById('jarvis-open-banner');
    if (old) old.remove();

    const banner = document.createElement('div');
    banner.id = 'jarvis-open-banner';
    banner.style.cssText = `
      position: fixed; top: 68px; left: 50%; transform: translateX(-50%);
      background: rgba(0,10,20,0.97); border: 1px solid #00f0ff;
      box-shadow: 0 0 32px rgba(0,240,255,0.5); border-radius: 10px;
      padding: 14px 24px; z-index: 9999; display: flex;
      align-items: center; gap: 16px; min-width: 320px; max-width: 90vw;
      font-family: 'Orbitron', monospace; font-size: 0.84rem; color: #00f0ff;
    `;
    
    const shortUrl = url.length > 50 ? url.slice(0, 47) + '...' : url;
    banner.innerHTML = `
      <span style="color:#ffd700; font-size:1.2rem;">⚡</span>
      <span>PROTOCOL READY:</span>
      <a href="${url}" target="_blank" rel="noopener" style="
        color: #00ff88; font-weight: bold; text-decoration: none;
        border: 1px solid #00ff88; padding: 4px 10px; border-radius: 6px;
        cursor: pointer; white-space: nowrap;
      " onclick="document.getElementById('jarvis-open-banner').remove()">
        🚀 Open Link Now
      </a>
      <button onclick="document.getElementById('jarvis-open-banner').remove()" style="
        background: none; border: none; color: #ff4444; cursor: pointer;
        font-size: 1.1rem; padding: 0 4px; margin-left: 4px;
      ">✕</button>
    `;
    
    document.body.appendChild(banner);
    // Auto-dismiss after 15 seconds
    setTimeout(() => { if (banner.parentNode) banner.remove(); }, 15000);
  }

  showAppNotificationBanner(appName) {
    const old = document.getElementById('jarvis-app-banner');
    if (old) old.remove();

    const banner = document.createElement('div');
    banner.id = 'jarvis-app-banner';
    banner.style.cssText = `
      position: fixed; top: 68px; left: 50%; transform: translateX(-50%);
      background: rgba(0,15,30,0.96); border: 1px solid #00ff88;
      box-shadow: 0 0 30px rgba(0,255,136,0.4); border-radius: 10px;
      padding: 12px 22px; z-index: 9999; display: flex;
      align-items: center; gap: 14px; min-width: 280px; max-width: 90vw;
      font-family: 'Orbitron', monospace; font-size: 0.82rem; color: #00ff88;
    `;
    banner.innerHTML = `
      <span style="font-size:1.2rem;">⚡</span>
      <span>PROTOCOL INITIALIZED: <strong>${appName}</strong> is running on your desktop.</span>
      <button onclick="document.getElementById('jarvis-app-banner').remove()" style="
        background: none; border: none; color: #888; cursor: pointer;
        font-size: 1.1rem; padding: 0 4px; margin-left: auto;
      ">✕</button>
    `;
    document.body.appendChild(banner);
    setTimeout(() => { if (banner.parentNode) banner.remove(); }, 6000);
  }

  initSettingsModal() {
    const modal = document.getElementById('settings-modal');
    const openBtn = document.getElementById('hud-settings-btn');
    const closeBtn = document.getElementById('settings-modal-close');
    const saveBtn = document.getElementById('settings-save-btn');
    const testKeyBtn = document.getElementById('settings-test-key-btn');
    const soundToggle = document.getElementById('hud-sound-toggle');

    if (openBtn && modal) {
      openBtn.onclick = async () => {
        modal.classList.add('active');
        // Fetch current settings
        try {
          const res = await fetch('/api/settings');
          const data = await res.json();
          const infoEl = document.getElementById('settings-key-status');
          if (infoEl) {
            infoEl.textContent = data.has_gemini_key ? `Active Key: ${data.masked_key}` : 'No API key registered.';
          }
        } catch (e) {}
      };
    }

    if (closeBtn && modal) {
      closeBtn.onclick = () => modal.classList.remove('active');
    }

    if (saveBtn) {
      saveBtn.onclick = async () => {
        const keyInput = document.getElementById('settings-api-key-input');
        const key = keyInput ? keyInput.value.trim() : '';
        // Basic validation: reject blank-spaced strings (likely not a real key)
        if (key && key.includes(' ')) {
          alert('⚠️ Invalid API key, sir. API keys should not contain spaces.\n\nGet yours at: aistudio.google.com → Get API Key → Create API Key');
          return;
        }
        try {
          const res = await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ gemini_api_key: key })
          });
          if (res.ok) {
            alert('Settings successfully updated, sir.');
            if (modal) modal.classList.remove('active');
          } else {
            const err = await res.json();
            alert('⚠️ ' + (err.detail || 'Failed to save settings.'));
          }
        } catch (e) {
          alert('Failed to save settings: ' + e.message);
        }
      };
    }

    if (testKeyBtn) {
      testKeyBtn.onclick = async () => {
        const keyInput = document.getElementById('settings-api-key-input');
        const key = keyInput ? keyInput.value.trim() : '';
        testKeyBtn.textContent = 'Testing...';
        try {
          const res = await fetch('/api/settings/test-key', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ gemini_api_key: key })
          });
          const data = await res.json();
          alert(data.message);
          if (data.success) {
            const infoEl = document.getElementById('settings-key-status');
            if (infoEl) {
              const activeKey = key || '';
              infoEl.textContent = activeKey ? `Active Key: ${activeKey.slice(0, 6)}...${activeKey.slice(-4)}` : 'Active Key: Configured';
            }
          }
        } catch (e) {
          alert('Connection test failed: ' + e.message);
        } finally {
          testKeyBtn.textContent = 'Test API Key';
        }
      };
    }

    if (soundToggle) {
      soundToggle.onclick = () => {
        if (window.jarvisAudio) {
          const isMuted = window.jarvisAudio.toggleMute();
          soundToggle.style.opacity = isMuted ? '0.4' : '1.0';
          soundToggle.title = isMuted ? 'Audio Muted' : 'Audio Active';
        }
      };
    }
  }
}

// Global bootstrap on DOM ready
document.addEventListener('DOMContentLoaded', () => {
  window.jarvisApp = new JarvisApp();
});
