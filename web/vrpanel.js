// VR: плавающая панель на canvas-текстуре + ввод (луч контроллера, щипок руки, тычок пальцем).
import * as THREE from 'three';
import { XRHandModelFactory } from 'three/addons/webxr/XRHandModelFactory.js';

const W = 1024, H = 1680, PW = 0.95, PH = PW * H / W;
const ACCENT = '#36d1ff';
const txt = (l) => (typeof l === 'function' ? l() : l);

export function createVRPanel(rows, getInfo, onChange) {
  const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H;
  const g = canvas.getContext('2d');
  const tex = new THREE.CanvasTexture(canvas); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(PW, PH), new THREE.MeshBasicMaterial({ map: tex, transparent: true, toneMapped: false }));
  let hits = [], hover = null, acc = 1, dirty = true;

  const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };

  function draw() {
    const info = getInfo(); hits = [];
    g.clearRect(0, 0, W, H);
    rr(4, 4, W - 8, H - 8, 28); g.fillStyle = 'rgba(7,11,17,0.94)'; g.fill();
    g.lineWidth = 2; g.strokeStyle = 'rgba(54,209,255,0.45)'; g.stroke();

    let y = 38;
    g.textBaseline = 'middle'; g.textAlign = 'left';
    g.fillStyle = '#e8f6ff'; g.font = '700 34px "Segoe UI", system-ui, sans-serif'; g.fillText('VR-СТЕНД · ДРОЗОФИЛА', 40, y + 18);
    g.fillStyle = '#7fa3b5'; g.font = '20px "Segoe UI", system-ui, sans-serif'; g.fillText('Вы — самка. Самцом управляет модель мозга.', 40, y + 56);
    y += 84;

    for (const row of rows) {
      if (row.head) {
        g.fillStyle = ACCENT; g.font = '600 18px "Segoe UI", system-ui, sans-serif';
        g.fillText(row.head.toUpperCase().split('').join(' '), 40, y + 22);
        g.fillStyle = 'rgba(54,209,255,0.25)'; g.fillRect(40, y + 38, W - 80, 1.5);
        y += 44; continue;
      }
      const h = row.color ? 46 : 48;
      let x0 = 40, w0 = W - 80;
      if (row.label) {
        if (row.color) { g.fillStyle = row.color; g.beginPath(); g.arc(52, y + h / 2, 7, 0, 7); g.fill(); }
        g.fillStyle = '#cfe8f2'; g.font = '24px "Segoe UI", system-ui, sans-serif';
        g.fillText(row.label, row.color ? 72 : 40, y + h / 2 + 1, 440);
        x0 = 520; w0 = W - 40 - x0;
      }
      const n = row.options.length, bw = (w0 - (n - 1) * 8) / n;
      row.options.forEach(([v, text, tone], i) => {
        const x = x0 + i * (bw + 8), on = row.get() === v, hv = hover && hover.row === row && hover.value === v;
        const c = tone || row.accent || ACCENT;
        rr(x, y, bw, h, 12);
        g.fillStyle = on ? hexA(c, 0.32) : hv ? 'rgba(54,209,255,0.18)' : '#0f1824'; g.fill();
        g.lineWidth = on || hv ? 2.5 : 1.5; g.strokeStyle = on ? c : hv ? ACCENT : '#1f2f40'; g.stroke();
        g.fillStyle = on ? '#fff' : '#9fc0d0'; g.font = `${on ? 600 : 500} 23px "Segoe UI", system-ui, sans-serif`;
        g.textAlign = 'center'; g.fillText(txt(text), x + bw / 2, y + h / 2 + 1, bw - 10); g.textAlign = 'left';
        hits.push({ x, y, w: bw, h, row, value: v });
      });
      y += h + 5;
    }

    // показания
    y += 10;
    g.fillStyle = '#7fa3b5'; g.font = '600 18px "Segoe UI", system-ui, sans-serif'; g.fillText('ИНТЕРЕС К САМКЕ', 40, y + 10, 250);
    rr(300, y, 560, 20, 10); g.fillStyle = '#0f1824'; g.fill();
    rr(300, y, Math.max(20, 560 * info.arousal), 20, 10); g.fillStyle = '#ff4d6d'; g.fill();
    g.fillStyle = '#e8f6ff'; g.font = '22px Consolas, monospace'; g.fillText(info.arousal.toFixed(2), 880, y + 10);
    y += 40;
    g.fillStyle = '#cfe8f2'; g.font = '22px "Segoe UI", system-ui, sans-serif';
    g.fillText(`Дистанция: ${info.dist.toFixed(2)} ед. (${(info.dist * 200).toFixed(0)} см)    Песня: ${info.song}`, 40, y + 10);
    if (info.choice) { y += 36; g.fillStyle = '#e5f06a'; g.fillText(`Выбор самца: ${info.choice}`, 40, y + 10); }
    if (info.msg) { g.fillStyle = '#4ade80'; g.fillText(info.msg, 40, y + 44, W - 80); }
    tex.needsUpdate = true; dirty = false;
  }
  const hexA = (h, a) => { const n = parseInt(h.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };

  return {
    mesh,
    pick(uv) {
      const px = uv.x * W, py = (1 - uv.y) * H;
      return hits.find((h) => px >= h.x && px <= h.x + h.w && py >= h.y && py <= h.y + h.h) || null;
    },
    setHover(h) { if ((hover && hover.row) !== (h && h.row) || (hover && hover.value) !== (h && h.value)) { hover = h; dirty = true; } },
    activate(h) { h.row.set(h.value); dirty = true; onChange(); },
    update(dt) { acc += dt; if (dirty || acc > 0.1) { acc = 0; draw(); } },
    size: { w: PW, h: PH },
  };
}

/** Контроллеры/руки: луч + выбор, тычок пальцем, сжатие (squeeze) = отказ */
export function createVRInput(renderer, scene, panel, onSqueeze) {
  const ray = new THREE.Raycaster(), tmp = new THREE.Vector3(), mat4 = new THREE.Matrix4();
  const handFactory = new XRHandModelFactory();
  const items = [0, 1].map((i) => {
    const c = renderer.xr.getController(i), hand = renderer.xr.getHand(i);
    const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, 0, -1)]),
      new THREE.LineBasicMaterial({ color: 0x36d1ff, transparent: true, opacity: 0.7 }));
    const dot = new THREE.Mesh(new THREE.SphereGeometry(0.008, 12, 8), new THREE.MeshBasicMaterial({ color: 0x36d1ff }));
    const it = { c, hand, line, dot, hit: null, prevZ: 1, cool: 0, on: false, src: null };
    c.add(line); line.visible = false; scene.add(c); scene.add(dot); dot.visible = false;
    hand.add(handFactory.createHandModel(hand, 'spheres')); scene.add(hand);
    c.addEventListener('connected', (e) => { it.src = e.data; it.on = true; line.visible = true; });
    c.addEventListener('disconnected', () => { it.on = false; line.visible = false; dot.visible = false; });
    c.addEventListener('selectstart', () => { if (it.hit) { panel.activate(it.hit); buzz(it); } });
    c.addEventListener('squeezestart', () => { onSqueeze(); buzz(it, 0.7); });
    return it;
  });
  const buzz = (it, v = 0.4) => { try { it.src?.gamepad?.hapticActuators?.[0]?.pulse(v, 30); } catch { /* нет вибрации */ } };

  return {
    /** луч контроллера i сейчас на панели (тогда нажатие - кнопка панели, а не захват мухи) */
    panelHit: (i) => !!items[i]?.hit,
    update(dt) {
      let any = null;
      for (const it of items) {
        if (it.cool > 0) it.cool -= dt;
        it.hit = null; it.dot.visible = false;
        if (!it.on) continue;
        it.c.updateMatrixWorld(true);
        mat4.identity().extractRotation(it.c.matrixWorld);
        ray.ray.origin.setFromMatrixPosition(it.c.matrixWorld);
        ray.ray.direction.set(0, 0, -1).applyMatrix4(mat4);
        const hi = ray.intersectObject(panel.mesh)[0];
        let len = 1.2;
        if (hi) {
          const h = panel.pick(hi.uv);
          len = hi.distance; it.dot.visible = true; it.dot.position.copy(hi.point);
          if (h) { it.hit = h; any = any || h; }
        }
        it.line.scale.z = len;

        // тычок указательным пальцем: пересечение плоскости панели спереди назад
        const tip = it.hand.joints && it.hand.joints['index-finger-tip'];
        if (tip && tip.position.lengthSq() > 0) {
          tip.getWorldPosition(tmp); panel.mesh.worldToLocal(tmp);
          const inside = Math.abs(tmp.x) < panel.size.w / 2 && Math.abs(tmp.y) < panel.size.h / 2;
          if (inside && tmp.z < 0.08 && tmp.z > -0.05) {
            const h = panel.pick({ x: tmp.x / panel.size.w + 0.5, y: tmp.y / panel.size.h + 0.5 });
            if (h) { any = any || h; if (it.prevZ > 0.03 && tmp.z < 0.015 && it.cool <= 0) { panel.activate(h); it.cool = 0.4; buzz(it, 0.5); } }
          }
          it.prevZ = tmp.z;
        }
      }
      panel.setHover(any);
    },
  };
}
