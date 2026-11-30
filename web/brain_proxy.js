// Тот же интерфейс, что у Brain, но мозг считается в Web Worker (brain_worker.js).
// ?worker=0 в адресе - считать в главном потоке (для отладки).
import { Brain as LocalBrain } from './brain.js';

export class Brain {
  static async load(url, opts = {}) {
    const useWorker = typeof Worker !== 'undefined' && new URLSearchParams(location.search).get('worker') !== '0';
    if (!useWorker) return LocalBrain.load(url, opts);
    try {
      const p = new Brain();
      await p._init(url, opts);
      return p;
    } catch (err) {
      console.warn('Worker недоступен, мозг в главном потоке:', err);
      return LocalBrain.load(url, opts);
    }
  }

  _init(url, opts = {}) {
    return new Promise((resolve, reject) => {
      this.w = new Worker(new URL('./brain_worker.js', import.meta.url), { type: 'module' });
      this.w.onerror = (e) => reject(e.message || e);
      this.w.onmessage = (e) => {
        const m = e.data;
        if (m.type === 'ready') {
          this.N = m.N; this.positions = m.positions; this.ref = m.ref; this.WpTrained = m.hasTrained;
          this.activity = new Float32Array(m.N);
          this._groups = m.groups;
          this._out = { turn: 0, forward: 0, wingExt: 0, pulse: 0, sine: 0, arousal: 0, takeoff: 0, gf: 0 };
          this.stats = { p1: 0, m6: 0, avoid: 0, drift: 0, rejections: 0 };
          this.inWorker = true;
          resolve();
        } else if (m.type === 'state') {
          this._out = m.out; this.stats = m.stats; this.ref = m.ref;
          this.activity.set(m.act);              // тот же массив - облако нейронов обновляется само
        }
      };
      this.w.postMessage({ type: 'init', url: new URL(url, location.href).href, dt: opts.dt });
    });
  }

  groups() { return this._groups; }
  outputs() { return this._out; }
  setInput(v) { this.w.postMessage({ type: 'input', v }); }
  setOpto(name, v) { this.w.postMessage({ type: 'opto', name, v }); }
  setMode(m) { this.w.postMessage({ type: 'mode', m }); }
  step() {}                                     // мозг идёт в своём потоке в реальном времени
}
