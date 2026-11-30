// Трёхмерное облако нейронов: яркость = активность, цвет = группа, линии = путь LC10a → P1/pC1 → DN → pIP10 → Song_VNC.
import * as THREE from 'three';

const PATH = [['LC10a', 'P1'], ['LC10a', 'pC1'], ['P1', 'DN'], ['pC1', 'DN'], ['DN', 'pIP10'], ['pIP10', 'Song_VNC']];

const vs = `
attribute float aAct; attribute vec3 aColor; uniform float uK; uniform float uSize;
varying vec3 vC; varying float vA;
void main(){
  vC = aColor; vA = aAct;
  vec4 mv = modelViewMatrix*vec4(position,1.0);
  gl_PointSize = max(1.5, uSize*(0.6+1.9*aAct)*uK/(-mv.z));
  gl_Position = projectionMatrix*mv;
}`;
const fs = `
varying vec3 vC; varying float vA;
void main(){
  float d = length(gl_PointCoord-0.5);
  float a = smoothstep(0.5,0.05,d);
  gl_FragColor = vec4(vC*(0.35+1.5*vA), a*(0.2+0.8*vA));
  #include <colorspace_fragment>
}`;

function label(text) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 64;
  const g = c.getContext('2d'); g.font = '600 30px "Segoe UI", system-ui, sans-serif';
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff'; g.fillText(text, 128, 34);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false }));
  s.scale.set(0.2, 0.05, 1); return s;
}

export function createBrainView(brain, radius = 0.45) {
  const root = new THREE.Group(), spin = new THREE.Group(); root.add(spin);
  const N = brain.activity.length, groups = brain.groups();

  const pos = new Float32Array(N * 3), col = new Float32Array(N * 3);
  for (let i = 0; i < N * 3; i++) pos[i] = brain.positions[i] * radius;
  const cen = {};
  for (const g of groups) {
    const c = new THREE.Color(g.color), m = new THREE.Vector3();
    for (const i of g.idx) { col.set([c.r, c.g, c.b], i * 3); m.add(new THREE.Vector3(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2])); }
    cen[g.name] = m.divideScalar(g.idx.length);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
  const actAttr = new THREE.BufferAttribute(brain.activity, 1);
  geo.setAttribute('aAct', actAttr);
  const mat = new THREE.ShaderMaterial({ vertexShader: vs, fragmentShader: fs, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uK: { value: 800 }, uSize: { value: 0.016 } } });
  const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; spin.add(pts);

  // контур-«голова»
  spin.add(new THREE.Mesh(new THREE.IcosahedronGeometry(radius * 1.12, 2), new THREE.MeshBasicMaterial({ color: 0x35d4ff, wireframe: true, transparent: true, opacity: 0.05, depthWrite: false })));

  // путь сигнала: линии + бегущие точки
  const edges = PATH.filter(([a, b]) => cen[a] && cen[b]);
  const lp = new Float32Array(edges.length * 6), lc = new Float32Array(edges.length * 6);
  edges.forEach(([a, b], i) => { cen[a].toArray(lp, i * 6); cen[b].toArray(lp, i * 6 + 3); });
  const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.BufferAttribute(lp, 3)); lg.setAttribute('color', new THREE.BufferAttribute(lc, 3));
  spin.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })));
  const PER = 3, pp = new Float32Array(edges.length * PER * 3), pc = new Float32Array(edges.length * PER * 3);
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); pg.setAttribute('color', new THREE.BufferAttribute(pc, 3));
  const pulses = new THREE.Points(pg, new THREE.PointsMaterial({ size: 0.022, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
  pulses.frustumCulled = false; spin.add(pulses);

  // подписи групп
  const labels = {};
  for (const g of groups) {
    const s = label(g.name); s.position.copy(cen[g.name]).multiplyScalar(1.15).add(new THREE.Vector3(0, 0.05, 0));
    spin.add(s); labels[g.name] = s;
  }
  const title = label(`MaleCNS · ${N} НЕЙРОНОВ`); title.scale.set(0.5, 0.125, 1); title.position.set(0, -radius * 1.35, 0); title.material.opacity = 0.55; root.add(title);

  const levels = {};
  const colOf = Object.fromEntries(groups.map((g) => [g.name, new THREE.Color(g.color)]));

  return {
    root, levels,
    update(dt, t, K) {
      spin.rotation.y += dt * 0.15;
      mat.uniforms.uK.value = K;
      actAttr.needsUpdate = true;
      for (const g of groups) {
        let s = 0; for (const i of g.idx) s += brain.activity[i];
        levels[g.name] = s / g.idx.length;
        labels[g.name].material.opacity = 0.3 + 0.7 * clamp01((levels[g.name] - 0.05) * 1.6);
      }
      edges.forEach(([a, b], e) => {
        const k = clamp01(Math.min(levels[a], levels[b]) * 1.6 - 0.1);
        const ca = colOf[a], cb = colOf[b], f = 0.06 + 0.9 * k;
        lc.set([ca.r * f, ca.g * f, ca.b * f, cb.r * f, cb.g * f, cb.b * f], e * 6);
        for (let j = 0; j < PER; j++) {
          const u = (t * 0.45 + j / PER + e * 0.13) % 1, i = (e * PER + j) * 3;
          pp[i] = cen[a].x + (cen[b].x - cen[a].x) * u; pp[i + 1] = cen[a].y + (cen[b].y - cen[a].y) * u; pp[i + 2] = cen[a].z + (cen[b].z - cen[a].z) * u;
          const pf = k > 0.15 ? 1.2 * k : 0; pc[i] = cb.r * pf; pc[i + 1] = cb.g * pf; pc[i + 2] = cb.b * pf;
        }
      });
      lg.attributes.color.needsUpdate = true; pg.attributes.position.needsUpdate = true; pg.attributes.color.needsUpdate = true;
    },
  };
}
const clamp01 = (x) => Math.min(1, Math.max(0, x));
