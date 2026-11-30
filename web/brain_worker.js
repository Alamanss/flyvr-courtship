// Мозг в отдельном потоке: считает в реальном времени и шлёт состояние в сцену ~30 раз в секунду.
// Сцена (главный поток) рисует плавно, даже если мозг на слабом шлеме (Quest 2) не успевает за кадром.
import { Brain } from './brain.js';

let brain = null, last = 0, sent = 0;

self.onmessage = async (e) => {
  const m = e.data;
  if (m.type === 'init') {
    brain = await Brain.load(m.url, { dt: m.dt });
    self.postMessage({
      type: 'ready', N: brain.N, positions: brain.positions, ref: brain.ref, hasTrained: !!brain.WpTrained,
      groups: brain.groups().map((g) => ({ name: g.name, label: g.label, color: g.color, idx: g.idx })),
    });
    last = performance.now();
    setInterval(tick, 8);
    return;
  }
  if (!brain) return;
  if (m.type === 'input') brain.setInput(m.v);          // каждое сообщение - отдельно, отказы не теряются
  else if (m.type === 'opto') brain.setOpto(m.name, m.v);
  else if (m.type === 'mode') brain.setMode(m.m);
};

function tick() {
  const now = performance.now();
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  brain.step(dt);
  if (now - sent > 33) {
    sent = now;
    const act = brain.activity.slice();
    self.postMessage({ type: 'state', out: { ...brain.outputs() }, stats: { ...brain.stats, simT: brain.t }, ref: brain.ref, act }, [act.buffer]);
  }
}
