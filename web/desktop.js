// Управление на десктопе: WASD двигает самку, мышь (с зажатой кнопкой) вращает камеру, колесо — масштаб.
import * as THREE from 'three';

export function createDesktopControls(dom, R, hooks) {
  const s = { x: 0, z: 0, yaw: 0, pitch: 0.35, dist: 1.7, fp: false, moving: 0 };
  const keys = new Set();
  let drag = false;

  addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT' || e.ctrlKey || e.metaKey) return;
    keys.add(e.code);
    if (e.code === 'Space') { e.preventDefault(); hooks.reject(); }
    if (e.code === 'KeyC') s.fp = !s.fp;
    if (e.code === 'KeyE') hooks.eyes();
    if (e.code === 'KeyM') hooks.mute();
    if (e.code.startsWith('Arrow')) e.preventDefault();
  });
  addEventListener('keyup', (e) => keys.delete(e.code));
  addEventListener('blur', () => keys.clear());
  // hooks.grab (режим «Экспериментатор»): нажатие на мухе берёт её, а не крутит камеру
  dom.addEventListener('pointerdown', (e) => {
    dom.setPointerCapture(e.pointerId);
    if (hooks.grab?.down(e)) { dom.style.cursor = 'grabbing'; return; }
    drag = true;
  });
  dom.addEventListener('pointerup', () => { drag = false; hooks.grab?.up(); dom.style.cursor = ''; });
  dom.addEventListener('pointermove', (e) => {
    if (hooks.grab?.move(e)) return;
    if (!drag) return;
    s.yaw -= e.movementX * 0.005;
    s.pitch = Math.min(1.25, Math.max(0.05, s.pitch + e.movementY * 0.004));
  });
  dom.addEventListener('wheel', (e) => {
    e.preventDefault();
    if (hooks.grab?.wheel(e)) return;
    s.dist = Math.min(5, Math.max(0.6, s.dist * (1 + Math.sign(e.deltaY) * 0.1)));
  }, { passive: false });

  return {
    s,
    update(dt) {
      const k = (a, b) => keys.has(a) || keys.has(b);
      const f = (k('KeyW', 'ArrowUp') ? 1 : 0) - (k('KeyS', 'ArrowDown') ? 1 : 0);
      const r = (k('KeyD', 'ArrowRight') ? 1 : 0) - (k('KeyA', 'ArrowLeft') ? 1 : 0);
      const sp = (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 1.3 : 0.8) * R;
      const sy = Math.sin(s.yaw), cy = Math.cos(s.yaw);
      let vx = -sy * f + cy * r, vz = -cy * f - sy * r;
      const l = Math.hypot(vx, vz); s.moving = l > 0 ? 1 : 0;
      if (l > 0) { vx /= l; vz /= l; s.x += vx * sp * dt; s.z += vz * sp * dt; }
      const rr = Math.hypot(s.x, s.z), lim = 0.95 * R; if (rr > lim) { s.x *= lim / rr; s.z *= lim / rr; }
    },
    applyCamera(cam) {
      const fx = -Math.sin(s.yaw), fz = -Math.cos(s.yaw);
      if (s.fp) {
        cam.position.set(s.x, 1.5, s.z); cam.rotation.order = 'YXZ'; cam.rotation.set(-(s.pitch - 0.35), s.yaw, 0);
      } else {
        const cp = Math.cos(s.pitch);
        cam.position.set(s.x - fx * s.dist * cp, 0.25 + s.dist * Math.sin(s.pitch), s.z - fz * s.dist * cp);
        cam.lookAt(s.x + fx * 0.5, 0.12, s.z + fz * 0.5);
      }
    },
  };
}
