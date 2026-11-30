// Режим «Экспериментатор»: мух можно брать и переносить по полу арены.
// Десктоп: мышь (зажать на мухе и тащить), колесо над мухой - повернуть.
// VR: луч контроллера или щипок руки на мухе - взять; муха едет по полу туда, куда смотрит луч; стик - повернуть.
// Модуль только двигает тела. Мозг самца продолжает работать; пока самца держат, ходить сам он не может.
import * as THREE from 'three';

const PICK_R = 0.32;                      // радиус захвата на полу, м (муха ~0.35 м)

export function createGrab({ renderer, camera, dom, bodies, arenaR, enabled, panelHit }) {
  const floor = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  const ray = new THREE.Raycaster(), hit = new THREE.Vector3(), mat4 = new THREE.Matrix4(), ndc = new THREE.Vector2();
  const lim = 0.93 * arenaR;
  // held: какая муха в руке и кем ('mouse' или индекс контроллера); off - смещение точки захвата от центра мухи
  const held = { who: null, by: null, offX: 0, offZ: 0, x: 0, z: 0 };
  const markers = {};
  for (const name of Object.keys(bodies)) {
    const m = new THREE.Mesh(new THREE.RingGeometry(0.26, 0.3, 40).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ color: 0x36d1ff, transparent: true, opacity: 0, depthWrite: false }));
    m.position.y = 0.01; markers[name] = m;
  }

  function nearest(x, z) {
    let best = null, bd = PICK_R;
    for (const [name, b] of Object.entries(bodies)) {
      if (b.active && !b.active()) continue;
      const p = b.get(), d = Math.hypot(p.x - x, p.z - z);
      if (d < bd) { bd = d; best = name; }
    }
    return best;
  }
  function take(name, by, x, z) {
    const p = bodies[name].get();
    Object.assign(held, { who: name, by, offX: p.x - x, offZ: p.z - z, x: p.x, z: p.z });
  }
  function moveTo(x, z) {
    if (!held.who) return;
    let nx = x + held.offX, nz = z + held.offZ;
    const r = Math.hypot(nx, nz); if (r > lim) { nx *= lim / r; nz *= lim / r; }
    held.x = nx; held.z = nz; bodies[held.who].set(nx, nz);
  }
  function release() { held.who = null; held.by = null; }

  // ---------- мышь ----------
  function mouseFloor(e) {
    const r = dom.getBoundingClientRect();
    ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    return ray.ray.intersectPlane(floor, hit) ? hit : null;
  }
  const mouse = {
    /** вызывается из desktop.js до вращения камеры; true = муха взята, камеру не крутить */
    down(e) {
      if (!enabled() || renderer.xr.isPresenting) return false;
      const p = mouseFloor(e); if (!p) return false;
      const name = nearest(p.x, p.z); if (!name) return false;
      take(name, 'mouse', p.x, p.z); return true;
    },
    move(e) { if (held.by !== 'mouse') return false; const p = mouseFloor(e); if (p) moveTo(p.x, p.z); return true; },
    up() { if (held.by === 'mouse') release(); },
    wheel(e) {
      if (!enabled() || renderer.xr.isPresenting) return false;
      const p = mouseFloor(e); const name = held.who || (p && nearest(p.x, p.z));
      if (!name) return false;
      bodies[name].turn(Math.sign(e.deltaY) * 0.25); return true;
    },
  };

  // ---------- VR ----------
  const ctrls = [0, 1].map((i) => {
    const c = renderer.xr.getController(i), it = { c, i, src: null };
    c.addEventListener('connected', (e) => { it.src = e.data; });
    c.addEventListener('disconnected', () => { it.src = null; if (held.by === i) release(); });
    c.addEventListener('selectstart', () => {
      if (!enabled() || panelHit(i)) return;
      const p = ctrlFloor(it); if (!p) return;
      const name = nearest(p.x, p.z); if (name) take(name, i, p.x, p.z);
    });
    c.addEventListener('selectend', () => { if (held.by === i) release(); });
    return it;
  });
  function ctrlFloor(it) {
    it.c.updateMatrixWorld(true);
    mat4.identity().extractRotation(it.c.matrixWorld);
    ray.ray.origin.setFromMatrixPosition(it.c.matrixWorld);
    ray.ray.direction.set(0, 0, -1).applyMatrix4(mat4);
    return ray.ray.intersectPlane(floor, hit) ? hit : null;
  }

  // взмах рукой/контроллером на самца = надвигающийся объект для его глаз (стимул, а не поведение)
  const prevP = [new THREE.Vector3(), new THREE.Vector3()], seen = [false, false], cur = new THREE.Vector3();
  const loom = { v: 0, x: 0, z: 0 };
  function handLoom(dt, target) {
    let best = 0;
    ctrls.forEach((it, i) => {
      const hand = renderer.xr.getHand(i), tip = hand.joints && hand.joints['index-finger-tip'];
      if (tip && tip.position.lengthSq() > 0) tip.getWorldPosition(cur);
      else if (it.src) cur.setFromMatrixPosition(it.c.matrixWorld);
      else { seen[i] = false; return; }
      const d1 = Math.hypot(cur.x - target.x, cur.y - 0.1, cur.z - target.z);
      if (seen[i] && dt > 0) {
        const d0 = Math.hypot(prevP[i].x - target.x, prevP[i].y - 0.1, prevP[i].z - target.z);
        const approach = (d0 - d1) / dt;                         // м/с к самцу
        if (d1 < 0.7 && approach > 1.0) {
          const v = Math.min(1, (approach - 1.0) / 1.5);
          if (v > best) { best = v; loom.x = cur.x; loom.z = cur.z; }
        }
      }
      prevP[i].copy(cur); seen[i] = true;
    });
    loom.v = Math.max(best, loom.v - dt * 4);                    // держится ~0.25 с, как кнопка «Угроза»
    return loom;
  }

  return {
    mouse, markers, held, handLoom,
    isHeld: (name) => held.who === name,
    update(dt) {
      const on = enabled();
      if (!on && held.who) release();
      if (typeof held.by === 'number') {
        const it = ctrls[held.by], p = ctrlFloor(it);
        if (p) moveTo(p.x, p.z);
        const ax = it.src?.gamepad?.axes;                       // стик (обычно axes[2]) - повернуть муху
        const sx = ax ? (Math.abs(ax[2] ?? 0) > Math.abs(ax[0] ?? 0) ? ax[2] : ax[0]) : 0;
        if (Math.abs(sx) > 0.25) bodies[held.who].turn(-sx * 2.5 * dt);
      }
      // кольцо под мухами: видно, что их можно брать; ярче у той, что в руке
      for (const [name, m] of Object.entries(markers)) {
        const p = bodies[name].get(); m.position.x = p.x; m.position.z = p.z;
        const act = !bodies[name].active || bodies[name].active();
        m.material.opacity = !on || !act ? 0 : held.who === name ? 0.9 : 0.25;
      }
    },
  };
}
