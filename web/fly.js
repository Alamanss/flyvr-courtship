// Процедурная муха (смотрит в -Z, длина ≈ 0.43 м). Самец и самка различаются цветом и брюшком.
import * as THREE from 'three';

function bandTexture(base, dark, tip) {
  const c = document.createElement('canvas'); c.width = 16; c.height = 128;
  const g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0, 0, 16, 128);
  g.fillStyle = dark;
  for (let i = 0; i < 5; i++) g.fillRect(0, 128 - 24 - i * 22, 16, 9);   // тёмные тергиты
  if (tip) { g.fillRect(0, 0, 16, 34); }                                   // тёмный кончик (v=1 — хвост)
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function glowTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 4, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.4, 'rgba(255,255,255,0.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}

export function createFly({ female = false } = {}) {
  const group = new THREE.Group();
  const mats = [];
  const mat = (o) => { const m = new THREE.MeshStandardMaterial(o); m.userData.base = o.opacity ?? 1; mats.push(m); return m; };

  const body = mat({ color: female ? 0xd9bb8c : 0x9a6532, roughness: 0.55, metalness: 0.05 });
  const abdMat = mat({ map: bandTexture(female ? '#d9bb8c' : '#a8733c', female ? '#6b4a2a' : '#1c1008', !female), roughness: 0.5 });
  const eyeMat = mat({ color: 0xd1102c, emissive: 0x6a0010, roughness: 0.25, flatShading: true });
  const legMat = mat({ color: female ? 0x8a6a42 : 0x4a3018, roughness: 0.7 });
  const wingMat = mat({ color: 0xcfefff, transparent: true, opacity: 0.32, roughness: 0.15, side: THREE.DoubleSide, depthWrite: false });

  const ell = (geo, m, sx, sy, sz, x, y, z) => {
    const me = new THREE.Mesh(geo, m); me.scale.set(sx, sy, sz); me.position.set(x, y, z); group.add(me); return me;
  };
  const sph = new THREE.SphereGeometry(1, 24, 16);
  const abdGeo = new THREE.SphereGeometry(1, 24, 16).rotateX(Math.PI / 2);   // ось вдоль Z — полосы идут поперёк тела
  const eyeGeo = new THREE.IcosahedronGeometry(1, 2);                        // гранёная сфера — «фасеточный» глаз

  ell(sph, body, 0.085, 0.08, 0.1, 0, 0.1, -0.02);                           // грудь
  ell(sph, body, 0.055, 0.05, 0.05, 0, 0.1, -0.15);                          // голова
  ell(abdGeo, abdMat, female ? 0.078 : 0.068, female ? 0.066 : 0.058, female ? 0.12 : 0.1, 0, 0.09, 0.125); // брюшко
  for (const s of [-1, 1]) ell(eyeGeo, eyeMat, 0.04, 0.045, 0.04, s * 0.042, 0.108, -0.158);  // глаза

  // Ноги: три пары, походка «треножник»
  const legs = [];
  const mkLeg = (side, p, z, zf) => {
    const pivot = new THREE.Group(); pivot.position.set(side * 0.04, 0.08, z);
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, 0, 0), new THREE.Vector3(side * 0.07, 0.045, zf * 0.4),
      new THREE.Vector3(side * 0.12, 0.02, zf), new THREE.Vector3(side * 0.15, -0.08, zf * 1.2)]);
    pivot.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 10, 0.0055, 6), legMat));
    group.add(pivot); legs.push({ pivot, grp: (p + (side > 0 ? 1 : 0)) % 2 });
  };
  [[-0.06, -0.07], [-0.015, 0.0], [0.04, 0.07]].forEach(([z, zf], p) => { mkLeg(-1, p, z, zf); mkLeg(1, p, z, zf); });

  // Крылья: поворот вокруг вертикальной оси у основания; сложены вдоль брюшка
  const wingGeo = new THREE.SphereGeometry(1, 20, 10).scale(0.05, 0.002, 0.15).translate(0, 0, 0.14);
  const wings = [-1, 1].map((side) => {
    const pivot = new THREE.Group(); pivot.position.set(side * 0.04, 0.152, -0.04);
    const w = new THREE.Mesh(wingGeo, wingMat); w.rotation.z = side * 0.12; pivot.add(w);
    pivot.rotation.y = side * 0.1; group.add(pivot); return { pivot, side };
  });

  // Свечение на полу — показывает интерес к самке
  const glowMat = new THREE.MeshBasicMaterial({ map: glowTexture(), color: 0xff4d6d, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.9).rotateX(-Math.PI / 2), glowMat);
  glow.position.y = 0.006; group.add(glow);

  let phase = 0;
  return {
    group,
    /** Крылья: ext 0..1 для левого/правого, vib 0..1 — вибрация во время песни */
    setWings(extL, extR, vib, t) {
      [extL, extR].forEach((ext, i) => {
        const { pivot, side } = wings[i];
        const fl = Math.sin(t * 2 * Math.PI * 32) * 0.09 * vib * ext;
        pivot.rotation.y = side * (0.1 + ext * 1.45 + fl);
      });
    },
    /** Ходьба: speed 0..1 */
    animate(dt, speed) {
      phase += dt * (2 + speed * 9);
      for (const l of legs) l.pivot.rotation.y = Math.sin(phase + l.grp * Math.PI) * 0.4 * Math.min(1, speed * 3);
    },
    /** Прозрачность всего тела (в VR самка почти невидима) */
    fade(o) {
      for (const m of mats) { m.opacity = m.userData.base * o; m.transparent = o < 1 || m.userData.base < 1; m.depthWrite = o >= 1 && m.userData.base >= 1; }
      glow.visible = o >= 1;
    },
    setGlow(v, hex) { glowMat.opacity = v * 0.9; if (hex) glowMat.color.set(hex); },
  };
}
