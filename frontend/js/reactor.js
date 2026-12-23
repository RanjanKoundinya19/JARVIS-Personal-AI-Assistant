// ========================================================
// J.A.R.V.I.S. ARC REACTOR ENGINE & VISUALIZER
// ========================================================

class ArcReactor {
  constructor() {
    this.stage = document.getElementById('reactor-stage');
    this.canvas = document.getElementById('reactor-canvas');
    this.statusTitle = document.getElementById('reactor-status-title');
    this.statusSub = document.getElementById('reactor-status-sub');
    this.bubble = document.getElementById('reactor-bubble');
    this.headerBadge = document.getElementById('hud-status-badge');
    
    this.currentState = 'idle';
    this.ctx = this.canvas ? this.canvas.getContext('2d') : null;
    this.animFrame = null;
    this.phase = 0;

    this.initCoils();
    this.startCanvasAnimation();
  }

  initCoils() {
    const coilsContainer = document.getElementById('reactor-coils');
    if (!coilsContainer) return;
    coilsContainer.innerHTML = '';
    const numCoils = 10;
    const radius = 64; // distance from center

    for (let i = 0; i < numCoils; i++) {
      const angle = (i / numCoils) * (Math.PI * 2);
      const x = Math.cos(angle) * radius;
      const y = Math.sin(angle) * radius;
      const deg = (angle * 180 / Math.PI) + 90;

      const coil = document.createElement('div');
      coil.className = 'reactor-coil';
      coil.style.transform = `translate(${x}px, ${y}px) rotate(${deg}deg)`;
      coilsContainer.appendChild(coil);
    }
  }

  setState(newState, customMessage = null, subtext = null) {
    if (!this.stage) return;
    this.currentState = newState;

    // Reset state classes
    this.stage.className = 'reactor-stage-container state-' + newState;

    // Update Header HUD status pill
    if (this.headerBadge) {
      this.headerBadge.className = 'status-badge status-' + newState;
      this.headerBadge.textContent = newState.toUpperCase();
    }

    const stateMeta = {
      idle: {
        title: 'J.A.R.V.I.S. ONLINE',
        sub: 'All systems operational. Ready for input.',
        sound: () => window.jarvisAudio && window.jarvisAudio.playBlip()
      },
      listening: {
        title: 'AUDIO SENSORS ACTIVE',
        sub: 'Listening for voice protocol...',
        sound: null // Silent continuous listening — no repetitive beeping
      },
      thinking: {
        title: 'ANALYZING NEURAL DATA',
        sub: 'Processing instruction through Gemini core...',
        sound: null
      },
      speaking: {
        title: 'SYNTHESIZING VOCAL RESPONSE',
        sub: 'Transmitting audio output...',
        sound: null
      },
      executing: {
        title: 'EXECUTING PROTOCOL',
        sub: customMessage || 'Running desktop automation task...',
        sound: () => window.jarvisAudio && window.jarvisAudio.playBlip()
      },
      completed: {
        title: 'PROTOCOL COMPLETED',
        sub: customMessage || 'Operation executed successfully.',
        sound: () => window.jarvisAudio && window.jarvisAudio.playSuccessChime()
      },
      failed: {
        title: 'SYSTEM MALFUNCTION / ERROR',
        sub: customMessage || 'Execution interrupted. Review diagnostic logs.',
        sound: () => window.jarvisAudio && window.jarvisAudio.playAlert()
      }
    };

    const info = stateMeta[newState] || stateMeta.idle;

    if (this.statusTitle) {
      this.statusTitle.textContent = info.title;
    }
    if (this.statusSub) {
      this.statusSub.textContent = subtext || info.sub;
    }
    if (customMessage && this.bubble) {
      this.bubble.textContent = customMessage;
    }

    if (info.sound) {
      info.sound();
    }
  }

  updateBubble(text) {
    if (this.bubble) {
      this.bubble.textContent = text;
    }
  }

  startCanvasAnimation() {
    if (!this.canvas || !this.ctx) return;
    const size = 320;
    this.canvas.width = size;
    this.canvas.height = size;
    const center = size / 2;

    const render = () => {
      this.phase += 0.05;
      this.ctx.clearRect(0, 0, size, size);

      if (this.currentState === 'listening') {
        // Draw expanding concentric audio ripple waves
        this.ctx.save();
        this.ctx.translate(center, center);
        for (let i = 1; i <= 3; i++) {
          const r = 70 + ((this.phase * 20 * i) % 75);
          const alpha = Math.max(0, 1 - (r - 70) / 75);
          this.ctx.beginPath();
          this.ctx.arc(0, 0, r, 0, Math.PI * 2);
          this.ctx.strokeStyle = `rgba(0, 255, 136, ${alpha * 0.7})`;
          this.ctx.lineWidth = 2;
          this.ctx.shadowBlur = 10;
          this.ctx.shadowColor = '#00ff88';
          this.ctx.stroke();
        }
        this.ctx.restore();
      } else if (this.currentState === 'speaking') {
        // Draw active oscillating voice waveform around circumference
        this.ctx.save();
        this.ctx.translate(center, center);
        const radius = 95;
        this.ctx.beginPath();
        for (let a = 0; a < Math.PI * 2; a += 0.1) {
          const wave = Math.sin(a * 8 + this.phase * 4) * 8;
          const r = radius + wave;
          const x = Math.cos(a) * r;
          const y = Math.sin(a) * r;
          if (a === 0) this.ctx.moveTo(x, y);
          else this.ctx.lineTo(x, y);
        }
        this.ctx.closePath();
        this.ctx.strokeStyle = 'rgba(96, 165, 250, 0.8)';
        this.ctx.lineWidth = 2;
        this.ctx.shadowBlur = 12;
        this.ctx.shadowColor = '#3b82f6';
        this.ctx.stroke();
        this.ctx.restore();
      } else if (this.currentState === 'thinking') {
        // Orbiting data particles
        this.ctx.save();
        this.ctx.translate(center, center);
        for (let i = 0; i < 6; i++) {
          const a = this.phase * 2 + (i * (Math.PI * 2 / 6));
          const r = 105;
          const x = Math.cos(a) * r;
          const y = Math.sin(a) * r;
          this.ctx.beginPath();
          this.ctx.arc(x, y, 3, 0, Math.PI * 2);
          this.ctx.fillStyle = '#ffbe0b';
          this.ctx.shadowBlur = 8;
          this.ctx.shadowColor = '#ffbe0b';
          this.ctx.fill();
        }
        this.ctx.restore();
      }

      this.animFrame = requestAnimationFrame(render);
    };

    render();
  }
}

window.arcReactor = null;
