// Песня самца: импульсная (≈230 Гц, интервал ≈35 мс, пачками) и синусоидальная (≈155 Гц), пространственный звук HRTF.
export class SongAudio {
  constructor() { this.ctx = null; this.muted = false; this.nextT = 0; this.train = 0; this.freq = 230; }

  /** Вызывать из пользовательского жеста (клик, клавиша, вход в VR) */
  start() {
    if (this.ctx) { this.ctx.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    const ctx = this.ctx = new AC();
    this.master = ctx.createGain(); this.master.gain.value = this.muted ? 0 : 0.8; this.master.connect(ctx.destination);
    this.panner = new PannerNode(ctx, { panningModel: 'HRTF', distanceModel: 'inverse', refDistance: 0.5, rolloffFactor: 1 });
    this.panner.connect(this.master);
    this.bus = ctx.createGain(); this.bus.connect(this.panner);
    // синус: основной тон + слабая гармоника
    this.sineGain = ctx.createGain(); this.sineGain.gain.value = 0; this.sineGain.connect(this.panner);
    for (const [f, a] of [[155, 1], [310, 0.25]]) {
      const o = ctx.createOscillator(); o.frequency.value = f; const g = ctx.createGain(); g.gain.value = a;
      o.connect(g).connect(this.sineGain); o.start();
    }
    this.buf = {};   // буферы импульсов по частоте создаём лениво
  }

  setMuted(m) { this.muted = m; if (this.master) this.master.gain.setTargetAtTime(m ? 0 : 0.8, this.ctx.currentTime, 0.05); }

  _pulseBuffer(f) {
    const key = Math.round(f / 5) * 5; if (this.buf[key]) return this.buf[key];
    const ctx = this.ctx, n = Math.round(ctx.sampleRate * 0.014), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < n; i++) d[i] = Math.sin(2 * Math.PI * key * i / ctx.sampleRate) * 0.5 * (1 - Math.cos(2 * Math.PI * i / (n - 1)));
    return (this.buf[key] = b);
  }

  /** out — выходы мозга; malePos, camPos, fwd, up — векторы {x,y,z} в метрах */
  update(out, malePos, camPos, fwd, up) {
    const ctx = this.ctx; if (!ctx) return;
    const now = ctx.currentTime, L = ctx.listener;
    if (L.positionX) {
      L.positionX.value = camPos.x; L.positionY.value = camPos.y; L.positionZ.value = camPos.z;
      L.forwardX.value = fwd.x; L.forwardY.value = fwd.y; L.forwardZ.value = fwd.z; L.upX.value = up.x; L.upY.value = up.y; L.upZ.value = up.z;
    }
    this.panner.positionX.value = malePos.x; this.panner.positionY.value = 0.1; this.panner.positionZ.value = malePos.z;
    this.sineGain.gain.setTargetAtTime(out.sine * 0.3, now, 0.04);

    // планирование импульсов на 120 мс вперёд
    if (this.nextT < now) this.nextT = now + 0.02;
    while (this.nextT < now + 0.12) {
      if (out.pulse < 0.05) { this.nextT = now + 0.05; break; }
      if (this.train <= 0) { this.nextT += 0.12 + Math.random() * 0.25; this.train = 8 + Math.floor(Math.random() * 14); this.freq = 205 + Math.random() * 40; continue; }
      const s = ctx.createBufferSource(); s.buffer = this._pulseBuffer(this.freq);
      const g = ctx.createGain(); g.gain.value = out.pulse * 0.9; s.connect(g).connect(this.bus); s.start(this.nextT);
      this.train--; this.nextT += 0.035 + (Math.random() - 0.5) * 0.006;
    }
  }
}
