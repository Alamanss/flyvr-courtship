// Запись сессии: 10 Гц, экспорт в CSV.
export class Logger {
  constructor(groupNames) {
    this.names = groupNames; this.rows = []; this.t0 = 0; this.acc = 0;
    this.header = ['t', 'female_x', 'female_y', 'female_speed', 'male_x', 'male_y', 'male_heading',
      'turn', 'forward', 'wingExt', 'pulse', 'sine', 'arousal',
      ...groupNames.map((n) => 'opto_' + n), 'mode', 'cva', 'rejection', ...groupNames.map((n) => 'act_' + n)];
  }
  start() { this.rows = []; this.t0 = performance.now(); this.acc = 0; }
  /** Вызывать каждый кадр во время записи; пишет строку раз в 0.1 с */
  tick(dt, d) {
    this.acc += dt; if (this.acc < 0.1) return; this.acc -= 0.1;
    const f = (v) => (typeof v === 'number' ? +v.toFixed(4) : v);
    this.rows.push([f((performance.now() - this.t0) / 1000), f(d.fx), f(d.fy), f(d.fspeed), f(d.mx), f(d.my), f(d.mh),
      f(d.out.turn), f(d.out.forward), f(d.out.wingExt), f(d.out.pulse), f(d.out.sine), f(d.out.arousal),
      ...this.names.map((n) => d.opto[n] ?? 0), d.mode, d.cva, d.rejection, ...this.names.map((n) => f(d.levels[n] ?? 0))]);
  }
  toCSV() { return [this.header, ...this.rows].map((r) => r.join(',')).join('\n'); }
  download() {
    const blob = new Blob([this.toCSV()], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    const p = (n) => String(n).padStart(2, '0'), d = new Date();
    a.download = `flyvr_${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}.csv`;
    document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
}
