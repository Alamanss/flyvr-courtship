// Мозг самца для VR: рабочая подсеть MaleCNS (data/subnet.json, вырезана science/export_subnet.py).
// Динамика та же, что в модели flycraft: dr/dt = (clip(W r + I + bias, 0, 1) - r) / tau.
// Обучение на отказах прямо в браузере: отказ -> импульс дофамина в aSP13 (PAM01) ->
// KC->MBON меняются по отсекам из коннектома, знак "+" (усиление, как у Zhao et al. 2018).
// Считывание поведения (поворот, ход, крыло) - упрощённое демо-правило, описано в README.

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const WALK = 0.3;   // базовая скорость ходьбы (доля максимальной), единственная константа поведения

const GROUP_DEFS = [
  { name: 'LC10a',    label: 'LC10a — зрение на самку',        color: '#4fd1ff' },
  { name: 'P1',       label: 'P1 — запуск интереса к самке',     color: '#ff4d6d' },
  // находка 30.11: половину возбуждения от запаха cVA к P1 несут эти нейроны (DC1 = aSP-f, плюс pIP-e и AVLP013).
  // У живых самцов cVA P1 подавляет (Clowney et al. 2015); «Выкл» показывает, что было бы без этого пути.
  { name: 'cvaP1',    label: 'DC1 (aSP-f) — путь запаха cVA к P1', color: '#c084fc' },
  { name: 'pC1',      label: 'pC1 — другие клетки решения',     color: '#ff9e4f' },
  { name: 'MB_KCg',   label: 'KC — клетки памяти (запах cVA)',  color: '#a78bfa' },
  { name: 'MBON_M6',  label: 'MBON01 (M6) — выход памяти',      color: '#4ade80' },
  { name: 'PAM_g5',   label: 'PAM01 (aSP13) — дофамин',         color: '#e5f06a' },
  { name: 'DN',       label: 'DN — нисходящие нейроны',         color: '#5b8cff' },
  { name: 'pIP10',    label: 'pIP10 — команда «песня»',         color: '#2dd4bf' },
  { name: 'Song_VNC', label: 'Брюшной узел — генератор песни',  color: '#f472b6' },
];

export class Brain {
  // url: JSON-подсеть; если в ней есть поле bin - массивы лежат рядом в двоичном файле (полный режим).
  // opts.dt - шаг мозга в секундах (0.01 по умолчанию; 0.02 вдвое дешевле, для слабых шлемов).
  static async load(url, opts = {}) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`нет ${url}: ${res.status}`);
    const d = await res.json();
    if (d.bin) {
      const r2 = await fetch(new URL(d.bin, new URL(url, self.location.href)).href);
      if (!r2.ok) throw new Error(`нет ${d.bin}: ${r2.status}`);
      const buf = await r2.arrayBuffer();
      const T = { float32: Float32Array, int32: Int32Array, uint16: Uint16Array };
      const A = {};
      for (const [k, v] of Object.entries(d.layout)) A[k] = new T[v.dtype](buf, v.offset, v.length);
      d.pos = A.pos; d.bias = A.bias; d.W = { indptr: A.indptr, indices: A.indices, data: A.data };
      d.Wp0 = A.Wp0; d.A = A.A; if (A.WpTrained) d.WpTrained = A.WpTrained;
    }
    const b = new Brain(d);
    if (opts.dt) b.dt = opts.dt;
    if (d.ref) Object.assign(b.ref, d.ref);     // калибровка посчитана заранее (быстрый старт на шлеме)
    else b._calibrate();
    return b;
  }

  constructor(d) {
    this.d = d;
    const N = this.N = d.meta.n;
    this.dt = d.meta.dt; this.tau = d.meta.tau;
    this.kcTarget = d.meta.kc_target;
    this.positions = new Float32Array(d.pos);
    this.activity = new Float32Array(N);
    this.r = this.activity;
    this.I = new Float32Array(N);
    this.x = new Float32Array(N);
    this.bias = new Float32Array(d.bias);
    this.indptr = new Int32Array(d.W.indptr);
    this.indices = new Int32Array(d.W.indices);
    this.data = new Float32Array(d.W.data);
    this.kc = new Int32Array(d.kc); this.mbon = new Int32Array(d.mbon); this.dan = new Int32Array(d.dan);
    this.nK = this.kc.length; this.nM = this.mbon.length; this.nD = this.dan.length;
    this.Wp0 = new Float32Array(d.Wp0);
    this.Wp = new Float32Array(d.Wp0);
    this.WpTrained = d.WpTrained ? new Float32Array(d.WpTrained) : null;
    this.A = new Float32Array(d.A);
    this.valL = new Float32Array(d.valL); this.valR = new Float32Array(d.valR);
    this.L = d.learn;
    this.trace = new Float32Array(this.nK);
    this.danBase = null;
    this.u = new Float32Array(this.nM);
    // KC->MBON разреженно: только существующие синапсы (~11% от плотной матрицы)
    const nz = [];
    for (let m = 0; m < this.nM; m++) for (let k = 0; k < this.nK; k++) if (this.Wp0[m * this.nK + k] !== 0) nz.push(m, k);
    this.nzN = nz.length / 2;
    this.nzM = new Int32Array(this.nzN); this.nzKr = new Int32Array(this.nzN); this.nzK = new Int32Array(this.nzN); this.nzI = new Int32Array(this.nzN);
    for (let e = 0; e < this.nzN; e++) {
      const m = nz[2 * e], k = nz[2 * e + 1];
      this.nzM[e] = m; this.nzK[e] = k; this.nzKr[e] = this.kc[k]; this.nzI[e] = m * this.nK + k;
    }

    // группы для сцены
    const g = d.groups, types = d.types;
    const p1 = new Set(g.p1);
    const byType = (f) => types.map((t, i) => (f(t, i) ? i : -1)).filter((i) => i >= 0);
    const idxOf = {
      LC10a: [...g.lc10a_L, ...g.lc10a_R],
      P1: g.p1,
      cvaP1: byType((t) => /^(LH003m|PVLP205m|LH008m|AVLP738m|AVLP013)$/.test(t)),   // как results/sets/exc50.json
      pC1: byType((t, i) => t.startsWith('pC1') && !p1.has(i)),
      MB_KCg: d.kc,
      MBON_M6: g.m6,
      PAM_g5: g.asp13,
      DN: byType((t) => /^(DN|pMP2|oDN|MDN)/.test(t)),
      pIP10: g.pip10,
      Song_VNC: g.song_vnc,
    };
    this._groups = GROUP_DEFS.map((def) => ({ ...def, idx: Int32Array.from(idxOf[def.name] || []) }))
      .filter((g) => g.idx.length > 0);                // пустые группы (нет в подсети) не показываем
    this.gi = { lcL: Int32Array.from(g.lc10a_L), lcR: Int32Array.from(g.lc10a_R),
                pher: Int32Array.from(g.fem_pher), cva: Int32Array.from(g.cva), asp13: Int32Array.from(g.asp13),
                p1: Int32Array.from(g.p1), pip10: Int32Array.from(g.pip10), m6: Int32Array.from(g.m6),
                cvaL: Int32Array.from(g.cva_L), cvaR: Int32Array.from(g.cva_R),
                loomL: Int32Array.from(g.loom_L), loomR: Int32Array.from(g.loom_R),
                dnaL: Int32Array.from(g.dna_L), dnaR: Int32Array.from(g.dna_R), fwd: Int32Array.from(g.fwd),
                gf: Int32Array.from(g.gf), dpr1: Int32Array.from(g.dpr1), tn1a: Int32Array.from(g.tn1a) };

    this.inp = { femaleBearing: 0, femaleDistance: 2, femaleSpeed: 0, cva: 0, rejection: 0, loom: 0, loomBearing: 0 };
    this.opto = {};
    this.mode = 'naive';
    this.learnMult = 1.0;           // скорость обучения как в опыте на полном мозге
    this.inputGain = 1.0;           // сила сенсорного входа от самки (1 = как в опытах на полном мозге)
    this.cvaNow = 0;
    this.tauRec = 3 * 3600 / Math.log(2);
    this.t = 0; this.daPulse = 0; this.acc = 0; this.wstep = 0;
    this.we = 0; this.lastRej = 0; this.nRej = 0;
    this.ref = { p1: 0.009, avoid: 0.06, pip10: 0.13, dna: 0.014, fwd: 0.002, dpr1: 0.03, tn1a: 0.02, gf: 0.3 };
    this._out = { turn: 0, forward: 0, wingExt: 0, pulse: 0, sine: 0, arousal: 0, takeoff: 0, gf: 0 };
    this.stats = { p1: 0, m6: 0, avoid: 0, drift: 0, rejections: 0 };
  }

  groups() { return this._groups; }
  outputs() { return this._out; }
  setOpto(name, v) { this.opto[name] = clamp(v, -1, 1); }
  setMode(m) {
    this.mode = m;
    if (m === 'trained') {
      if (this.WpTrained) this.Wp.set(this.WpTrained);       // веса после 5 мин обучения на полном мозге
      else this._quickTrain(40);                              // запасной путь: 40 с отказов прямо здесь
    }
    if (m === 'naive') { this.Wp.set(this.Wp0); this.nRej = 0; }
  }
  setInput(i) {
    Object.assign(this.inp, i);
    if (i.rejection > 0.5 && this.t - this.lastRej > 0.8) {   // отказ -> 1 с дофамина в aSP13
      this.daPulse = 1.0; this.lastRej = this.t || 0; this.nRej++;
    }
  }

  // Калибровка считывания (не правила поведения): каждый выход нормируется на ответ ЭТОЙ ЖЕ модели
  // в стандартной сцене - самка сбоку (DNa), самка впереди (P1, ход), P1 включён (pIP10, песня),
  // надвигающийся объект (гигантское волокно), оплодотворённая самка до обучения (избегание MBON).
  _calibrate() {
    const save = this.Wp.slice(), saveOpto = this.opto;
    const run = (inp, opto = {}) => {
      this.opto = opto; this.r.fill(0);
      for (let k = 0; k < 400; k++) { this._setI(inp); this._substep(); }
    };
    const ref = this.ref, mx = (a, b) => Math.max(1e-5, a, b);
    run({ lcL: 1 }); const dL = this._mean(this.gi.dnaL), fL = this._mean(this.gi.fwd);
    run({ lcR: 1 }); const dR = this._mean(this.gi.dnaR), fR = this._mean(this.gi.fwd);
    run({ lcL: 1, lcR: 1, pher: 1 }); ref.p1 = mx(this._mean(this.gi.p1), 0); const fF = this._mean(this.gi.fwd);
    ref.dna = mx(dL, dR); ref.fwd = Math.max(1e-3, fL, fR, fF);          // эталоны по нескольким сценам
    const avM = (run({ lcL: 1, lcR: 1, pher: 1, cva: 1 }), this._avoid());
    const avV = (run({ lcL: 1, lcR: 1, pher: 1 }), this._avoid());
    ref.avoid = Math.max(1e-3, Math.abs(avM), Math.abs(avV));
    run({}, { P1: 1 }); ref.pip10 = mx(this._mean(this.gi.pip10), 0); ref.dpr1 = mx(this._mean(this.gi.dpr1), 0); ref.tn1a = mx(this._mean(this.gi.tn1a), 0);
    run({ loomL: 1 }); ref.gf = mx(this._mean(this.gi.gf), 0);
    this.opto = saveOpto; this.Wp.set(save); this.r.fill(0); this.t = 0;
  }

  _quickTrain(sec) {
    const saveR = this.r.slice(), t0 = this.t;
    this.r.fill(0);
    for (let t = 0; t < sec; t += 0.1) {
      const rej = Math.round(t * 10) % 80 === 0 ? 1 : 0;          // отказ каждые 8 с
      this.setInput({ femaleBearing: 0.2, femaleDistance: 0.2, femaleSpeed: 0.1, cva: 1, rejection: rej });
      this.step(0.1);
    }
    this.r.set(saveR); this.t = t0; this.lastRej = -10;
  }

  _mean(idx) { let s = 0; for (const i of idx) s += this.r[i]; return idx.length ? s / idx.length : 0; }
  _avoid() {
    let s = 0;
    for (let m = 0; m < this.nM; m++) s -= (this.valL[m] + this.valR[m]) * this.u[m];
    return s;
  }
  // входы: {lcL, lcR, pher, cva, cvaSide (-1..1, + = слева), loomL, loomR, da}
  _setI(v) {
    const I = this.I, g = this.gi; I.fill(0);
    const add = (idx, x) => { if (x) for (const i of idx) I[i] += x; };
    add(g.lcL, v.lcL); add(g.lcR, v.lcR); add(g.pher, v.pher); add(g.asp13, v.da);
    add(g.loomL, v.loomL); add(g.loomR, v.loomR);
    const c = v.cva || 0; this.cvaNow = c;
    if (c) {                                   // cVA: общий вход + перекос по антеннам (сумма сохраняется)
      add(g.cva, c);
      const sd = v.cvaSide || 0;
      add(g.cvaL, c * sd); add(g.cvaR, -c * sd);
    }
  }

  _substep() {
    const { N, r, x, I, bias, indptr, indices, data, kc, mbon, Wp, nK, nM, u } = this;
    for (let i = 0; i < N; i++) {
      let s = I[i] + bias[i];
      for (let p = indptr[i], e = indptr[i + 1]; p < e; p++) s += data[p] * r[indices[p]];
      x[i] = s;
    }
    u.fill(0);                                 // KC -> MBON (обучаемые веса, разреженно)
    const { nzN, nzM, nzKr, nzI } = this;
    for (let e = 0; e < nzN; e++) { const rk = r[nzKr[e]]; if (rk) u[nzM[e]] += Wp[nzI[e]] * rk; }
    for (let m = 0; m < nM; m++) x[mbon[m]] += u[m];
    const a = this.dt / this.tau;
    for (let i = 0; i < N; i++) r[i] += a * (clamp(x[i]) - r[i]);
    let sk = 0; for (let k = 0; k < nK; k++) sk += r[kc[k]];   // нормировка KC (роль APL), как в полном мозге
    const mk = sk / this.L.kc_total;
    if (this.kcTarget && mk > this.kcTarget) { const f = this.kcTarget / mk; for (let k = 0; k < nK; k++) r[kc[k]] *= f; }
    // Демо-допущение: в модели flycraft активность KC после запаха держится сама (известное свойство
    // модели, в опытах состояние сбрасывают между пробами). В стенде без запаха KC гаснут за ~0.5 с.
    if (this.cvaNow < 0.02) { const f = Math.exp(-this.dt / 0.5); for (let k = 0; k < nK; k++) r[kc[k]] *= f; }
    this._applyOpto();
  }

  _applyOpto() {
    for (const g of this._groups) {
      const v = this.opto[g.name];
      if (v > 0.5) for (const i of g.idx) this.r[i] = 1;
      else if (v < -0.5) for (const i of g.idx) this.r[i] = 0;
    }
  }

  // обучение раз в шаг мира (0.1 с): след KC, дофамин по отсекам, усиление KC->MBON, медленный возврат
  _learn(stepDt) {
    const { r, kc, dan, nK, nM, nD, A, Wp, Wp0, trace, L } = this;
    const dec = Math.exp(-stepDt / L.trace_tau);
    for (let k = 0; k < nK; k++) trace[k] = trace[k] * dec + r[kc[k]];
    if (!this.danBase) this.danBase = Float32Array.from(dan, (i) => r[i]);
    const dm = new Float32Array(nM);
    for (let j = 0; j < nD; j++) {
      const v = r[dan[j]];
      this.danBase[j] += (v - this.danBase[j]) * (stepDt / L.baseline_tau);
      const e = v - this.danBase[j];
      if (e > 0) for (let m = 0; m < nM; m++) dm[m] += A[m * nD + j] * e;
    }
    const lr = L.lr * this.learnMult, rec = stepDt / this.tauRec;
    const { nzN, nzM, nzK, nzI } = this;
    let drift = 0, base = 0;
    for (let e = 0; e < nzN; e++) {
      const i = nzI[e], w0 = Wp0[i];
      let w = Wp[i] + lr * dm[nzM[e]] * trace[nzK[e]] + (w0 - Wp[i]) * rec;
      w = Math.min(L.w_max, Math.max(L.w_min, w));
      Wp[i] = w; drift += Math.abs(w - w0); base += Math.abs(w0);
    }
    this.stats.drift = base ? drift / base : 0;
  }

  step(dt) {
    dt = Math.min(dt, 0.1);
    this.t = (this.t || 0) + dt;
    const I = this.inp;
    // --- сенсоры (кодирование стимула, не поведение) ---
    // Самок может быть несколько (опыт с выбором): входы от каждой складываются так же, как у живой мухи
    // складываются изображения на сетчатке и запахи на антеннах.
    const F = I.females || [{ bearing: I.femaleBearing, distance: I.femaleDistance, cva: I.cva }];
    let lcL = 0, lcR = 0, pher = 0, cva = 0, cvaS = 0;
    for (const f of F) {
      const d = f.distance, b = f.bearing;
      // зрение: самка в левом поле -> левые LC10a; сила падает с расстоянием, сзади слабее
      const vis = Math.exp(-Math.max(0, d - 0.08) / 0.45) * (0.35 + 0.65 * Math.max(0, Math.cos(b * 0.6)));
      const side = clamp(0.5 + 0.5 * Math.sin(b));
      lcL += vis * side * 2; lcR += vis * (1 - side) * 2;
      if (d < 0.14) pher = 1;                                        // касание лапками -> контактный феромон
      const c = (f.cva || 0) * Math.exp(-Math.max(0, d - 0.05) / 0.5);   // запах падает с расстоянием
      cva += c; cvaS += c * Math.sin(b);                             // с какой стороны пахнет
    }
    lcL = Math.min(2, lcL); lcR = Math.min(2, lcR); cva = Math.min(1, cva);   // в пределах калибровки одной самки
    const cvaSide = cva > 0 ? clamp(cvaS / Math.max(cva, 1e-6), -1, 1) : 0;
    const lb = I.loomBearing || 0, loom = clamp(I.loom || 0);        // надвигающийся объект (рука)
    const G = this.inputGain;
    const v = { lcL: G * lcL, lcR: G * lcR, pher: G * pher, cva, cvaSide,
                loomL: loom * clamp(0.5 + 0.5 * Math.sin(lb)) * 2, loomR: loom * clamp(0.5 - 0.5 * Math.sin(lb)) * 2 };

    this.acc += dt;
    while (this.acc >= this.dt) {
      this.acc -= this.dt;
      v.da = this.daPulse > 0 ? 1 : 0;
      this._setI(v);
      this._substep();
      if (++this.wstep % 10 === 0) { this._learn(this.dt * 10); this.daPulse = Math.max(0, this.daPulse - this.dt * 10); }
    }

    // --- считывание поведения ТОЛЬКО с нейронов (нормировка на ответ этой же модели, см. _calibrate) ---
    const ref = this.ref, g = this.gi, nrm = (idx, r) => clamp(this._mean(idx) / r, 0, 1.5);
    const dnaL = nrm(g.dnaL, ref.dna), dnaR = nrm(g.dnaR, ref.dna);   // DNa01/02: поворот
    // выученное избегание: тяга MBON левого и правого грибовидного тела (считывание flycraft, mb_valence)
    let aL = 0, aR = 0;
    for (let m = 0; m < this.nM; m++) { aL -= this.valL[m] * this.u[m]; aR -= this.valR[m] * this.u[m]; }
    const mbTurn = (aR - aL) / ref.avoid;                              // избегание слева -> поворот вправо
    const o = this._out;
    o.turn = clamp((dnaL - dnaR) + mbTurn, -1, 1);                     // + = влево
    // ход: базовая постоянная скорость ходьбы (свойство тела, как в flycraft: модель не даёт сигнала хода
    // к самке - DNg97/100 на неё почти не отвечают) + добавка от DNg97/DNg100. НАПРАВЛЕНИЕ выбирают нейроны.
    o.forward = clamp(WALK + nrm(g.fwd, ref.fwd));
    const wT = clamp(nrm(g.pip10, ref.pip10));                         // pIP10 -> крыло
    this.we += (wT - this.we) * (1 - Math.exp(-dt / (wT > this.we ? 0.12 : 0.5)));   // инерция крыла
    o.wingExt = this.we;
    o.pulse = clamp(nrm(g.dpr1, ref.dpr1));                            // dPR1 -> импульсная песня
    o.sine = clamp(nrm(g.tn1a, ref.tn1a));                             // TN1a -> синусоидальная
    o.arousal = clamp(nrm(g.p1, ref.p1));                              // P1
    o.gf = nrm(g.gf, ref.gf);
    o.takeoff = o.gf > 0.5 ? 1 : 0;                                    // гигантское волокно -> взлёт
    const avoid = aL + aR;
    Object.assign(this.stats, { p1: this._mean(g.p1), m6: this._mean(g.m6), avoid, aL, aR, rejections: this.nRej });
  }
}
