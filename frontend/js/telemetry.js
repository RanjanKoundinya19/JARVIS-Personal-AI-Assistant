// ========================================================
// J.A.R.V.I.S. REAL-TIME TELEMETRY & HARDWARE MONITOR
// ========================================================

class TelemetryMonitor {
  constructor() {
    this.ws = null;
    this.cpuHistory = new Array(25).fill(0);
    this.ramHistory = new Array(25).fill(0);
    this.isPolling = false;
    this.pollInterval = null;
    this.activeRemindersNotified = new Set();
    
    this.initWebSocket();
    this.initChart();
  }

  initWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/telemetry`;

    try {
      this.ws = new WebSocket(wsUrl);

      this.ws.onopen = () => {
        // WebSocket connected
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'telemetry_update') {
            this.updateUi(data.metrics);
            if (data.due_reminders && data.due_reminders.length > 0) {
              this.handleReminders(data.due_reminders);
            }
          }
        } catch (e) {}
      };

      this.ws.onerror = () => {
        this.fallbackPolling();
      };

      this.ws.onclose = () => {
        this.fallbackPolling();
      };
    } catch (e) {
      this.fallbackPolling();
    }
  }

  fallbackPolling() {
    if (this.isPolling) return;
    this.isPolling = true;

    this.pollInterval = setInterval(async () => {
      try {
        const res = await fetch('/api/system/status');
        if (res.ok) {
          const metrics = await res.json();
          this.updateUi(metrics);
        }
      } catch (e) {}
    }, 2000);
  }

  updateUi(metrics) {
    if (!metrics) return;

    const cpuPct = metrics.cpu.percent || 0;
    const ramPct = metrics.memory.percent || 0;
    const batPct = metrics.battery.percent || 100;
    const isCharging = metrics.battery.plugged;

    // Shift history queues
    this.cpuHistory.push(cpuPct);
    this.cpuHistory.shift();

    this.ramHistory.push(ramPct);
    this.ramHistory.shift();

    this.renderChart();

    // 1. Update Header Pills
    const cpuPill = document.getElementById('hdr-cpu-val');
    if (cpuPill) cpuPill.textContent = `${cpuPct}%`;

    const ramPill = document.getElementById('hdr-ram-val');
    if (ramPill) ramPill.textContent = `${ramPct}%`;

    const batPill = document.getElementById('hdr-bat-val');
    if (batPill) batPill.textContent = `${batPct}%${isCharging ? ' ⚡' : ''}`;

    // 2. Update SVG Circular Dials
    this.updateDial('dial-cpu', cpuPct);
    this.updateDial('dial-ram', ramPct);
    this.updateDial('dial-bat', batPct);

    // 3. Update Text Values
    const cpuText = document.getElementById('val-cpu-text');
    if (cpuText) cpuText.textContent = `${cpuPct}%`;

    const ramText = document.getElementById('val-ram-text');
    if (ramText) ramText.textContent = `${metrics.memory.used_gb} GB / ${metrics.memory.total_gb} GB (${ramPct}%)`;

    const batText = document.getElementById('val-bat-text');
    if (batText) batText.textContent = `${batPct}% (${isCharging ? 'Plugged In / AC' : 'On Battery'})`;

    const uptimeText = document.getElementById('val-uptime-text');
    if (uptimeText) uptimeText.textContent = metrics.computer_info.uptime || '--';

    // 4. Update Storage bars
    const storageBox = document.getElementById('telemetry-storage-list');
    if (storageBox && metrics.storage) {
      storageBox.innerHTML = '';
      metrics.storage.forEach(drive => {
        const row = document.createElement('div');
        row.className = 'storage-bar-wrapper';
        row.innerHTML = `
          <div style="display:flex; justify-content:space-between; font-size:0.8rem;">
            <span><strong>Drive ${drive.mountpoint}</strong> (${drive.fstype})</span>
            <span>${drive.used_gb} GB / ${drive.total_gb} GB (${drive.percent}%)</span>
          </div>
          <div class="storage-progress-bg">
            <div class="storage-progress-fill" style="width: ${drive.percent}%"></div>
          </div>
        `;
        storageBox.appendChild(row);
      });
    }

    // 5. Update Spec Sheet
    const specTable = document.getElementById('telemetry-spec-table');
    if (specTable && metrics.computer_info) {
      specTable.innerHTML = `
        <tr><td>Operating System</td><td><strong>${metrics.computer_info.os} ${metrics.computer_info.os_release}</strong></td></tr>
        <tr><td>System Architecture</td><td><strong>${metrics.computer_info.architecture}</strong></td></tr>
        <tr><td>Processor</td><td><strong>${metrics.computer_info.processor || 'Intel/AMD Core Processor'}</strong></td></tr>
        <tr><td>Logical / Physical Cores</td><td><strong>${metrics.cpu.logical_cores} Logical / ${metrics.cpu.physical_cores} Physical</strong></td></tr>
        <tr><td>Host Name</td><td><strong>${metrics.computer_info.hostname}</strong></td></tr>
        <tr><td>System Boot Time</td><td><strong>${metrics.computer_info.boot_time}</strong></td></tr>
        <tr><td>Python Environment</td><td><strong>Python ${metrics.computer_info.python_version}</strong></td></tr>
      `;
    }
  }

  updateDial(elementId, percent) {
    const el = document.getElementById(elementId);
    if (!el) return;
    const circle = el.querySelector('.dial-circle-progress');
    const label = el.querySelector('.svg-dial-value');
    if (label) label.textContent = `${Math.round(percent)}%`;

    if (circle) {
      const radius = circle.r.baseVal.value;
      const circumference = 2 * Math.PI * radius;
      const offset = circumference - (percent / 100) * circumference;
      circle.style.strokeDasharray = `${circumference} ${circumference}`;
      circle.style.strokeDashoffset = offset;
    }
  }

  initChart() {
    this.canvas = document.getElementById('telemetry-chart');
    if (this.canvas) {
      this.ctx = this.canvas.getContext('2d');
    }
  }

  renderChart() {
    if (!this.canvas || !this.ctx) return;
    const w = this.canvas.width;
    const h = this.canvas.height;
    this.ctx.clearRect(0, 0, w, h);

    // Grid lines
    this.ctx.strokeStyle = 'rgba(0, 240, 255, 0.08)';
    this.ctx.lineWidth = 1;
    for (let y = 0; y <= h; y += h / 4) {
      this.ctx.beginPath();
      this.ctx.moveTo(0, y);
      this.ctx.lineTo(w, y);
      this.ctx.stroke();
    }

    // Draw CPU Line (Cyan)
    this.drawLine(this.cpuHistory, '#00f0ff', 'rgba(0, 240, 255, 0.15)', w, h);

    // Draw RAM Line (Blue)
    this.drawLine(this.ramHistory, '#3b82f6', 'rgba(59, 130, 246, 0.1)', w, h);
  }

  drawLine(data, strokeColor, fillColor, w, h) {
    const step = w / (data.length - 1);
    this.ctx.beginPath();
    data.forEach((val, i) => {
      const x = i * step;
      const y = h - (val / 100) * (h - 10) - 5;
      if (i === 0) this.ctx.moveTo(x, y);
      else this.ctx.lineTo(x, y);
    });

    this.ctx.strokeStyle = strokeColor;
    this.ctx.lineWidth = 2;
    this.ctx.shadowBlur = 6;
    this.ctx.shadowColor = strokeColor;
    this.ctx.stroke();

    // Fill underneath
    this.ctx.lineTo(w, h);
    this.ctx.lineTo(0, h);
    this.ctx.closePath();
    this.ctx.fillStyle = fillColor;
    this.ctx.shadowBlur = 0;
    this.ctx.fill();
  }

  handleReminders(reminders) {
    reminders.forEach(r => {
      const key = `${r.id}_${r.due_date}_${r.due_time}`;
      if (!this.activeRemindersNotified.has(key)) {
        this.activeRemindersNotified.add(key);

        if (window.jarvisAudio) window.jarvisAudio.playAlert();
        if (window.arcReactor) {
          window.arcReactor.setState('executing', `REMINDER: ${r.title} is now due!`);
        }
        if (window.voiceAssistant) {
          window.voiceAssistant.speak(`Pardon the interruption, sir. Reminder: ${r.title} is due.`);
        }

        // Show HUD notification banner
        const notif = document.createElement('div');
        notif.className = 'hud-card';
        notif.style.position = 'fixed';
        notif.style.bottom = '90px';
        notif.style.right = '24px';
        notif.style.zIndex = '999';
        notif.style.borderColor = '#ffbe0b';
        notif.style.boxShadow = '0 0 25px rgba(255, 190, 11, 0.4)';
        notif.innerHTML = `
          <div style="font-family:var(--font-hud); color:#ffbe0b; font-size:0.85rem; margin-bottom:4px;">⏰ TASK REMINDER DUE</div>
          <div style="font-size:1rem; font-weight:600;">${r.title}</div>
          <div style="font-size:0.8rem; color:var(--text-muted);">${r.description || ''}</div>
          <button class="hud-btn hud-btn-primary" style="margin-top:8px; padding:4px 10px; font-size:0.75rem;" onclick="this.parentElement.remove()">Dismiss</button>
        `;
        document.body.appendChild(notif);
        setTimeout(() => notif.remove(), 12000);
      }
    });
  }
}

window.telemetryMonitor = null;
