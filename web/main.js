// VR-стенд поведения дрозофилы: сцена, ввод, главный цикл.
import * as THREE from 'three';
import { Brain } from './brain_proxy.js';
import { createArena } from './arena.js';
import { createFly } from './fly.js';
import { createBrainView } from './brainview.js';
import { SongAudio } from './audio.js';
import { Logger } from './logger.js';
import { buildRows, mountHtml } from './controls.js';
import { createVRPanel, createVRInput } from './vrpanel.js';
import { createEyes } from './eyes.js';
import { createDesktopControls } from './desktop.js';
import { createTour } from './tour.js';
import { createGrab } from './grab.js';

const R = 2;                          // метров в одной единице арены
const $ = (id) => document.getElementById(id);
const wrapPi = (a) => Math.atan2(Math.sin(a), Math.cos(a));

// ---------- рендерер и сцена ----------
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setClearColor(0x04060a, 1);
renderer.xr.enabled = true;
renderer.xr.setReferenceSpaceType('local-floor');
$('app').append(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x04060a);
scene.fog = new THREE.FogExp2(0x04060a, 0.04);
const camera = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, 0.03, 80);
camera.position.set(0, 1, 2);

const arena = createArena(scene, R);
const maleFly = createFly({ female: false }), femFly = createFly({ female: true });
scene.add(maleFly.group, femFly.group);
const fem2Fly = createFly({ female: true });                  // вторая самка (опыт с выбором)
fem2Fly.group.visible = false; scene.add(fem2Fly.group);

// подписи над самками: номер и статус (видно и в VR)
function makeLabel() {
  const c = document.createElement('canvas'); c.width = 512; c.height = 112;
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  sp.scale.set(0.62, 0.136, 1); let last = '';
  return {
    sp,
    set(text, color) {
      if (text === last) return; last = text;
      const g = c.getContext('2d'); g.clearRect(0, 0, 512, 112);
      g.fillStyle = 'rgba(7,11,17,0.82)'; g.beginPath(); g.roundRect(4, 8, 504, 96, 22); g.fill();
      g.strokeStyle = color; g.lineWidth = 4; g.stroke();
      g.fillStyle = '#e8f6ff'; g.font = '600 40px "Segoe UI", system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillText(text, 256, 58, 480); tex.needsUpdate = true;
    },
  };
}
const lab1 = makeLabel(), lab2 = makeLabel();
scene.add(lab1.sp, lab2.sp);

// ---------- мозг и состояние ----------
const FULL = new URLSearchParams(location.search).get('net') === 'full';   // полный режим: 40 тыс. нейронов, связи x6
const brain = await Brain.load(FULL ? 'data/full.json' : 'data/subnet.json', { dt: FULL ? 0.02 : undefined });
document.getElementById('loader')?.classList.add('done');
setTimeout(() => document.getElementById('loader')?.remove(), 900);
// role: 'female' - самка это вы (голова в VR, WASD на десктопе); 'exp' - экспериментатор: обе мухи берутся руками
// femCount 2 = опыт с выбором; cva / cva2 - оплодотворённая (несёт метку cVA) ли самка 1 / самка 2
const state = { opto: {}, mode: 'naive', cva: 1, eyes: false, sound: true, rec: false, role: 'female', femWander: 0,
                femCount: 1, cva2: 0 };
const logger = new Logger(brain.groups().map((g) => g.name));
const audio = new SongAudio();
const info = { arousal: 0, dist: 0, song: 'нет', msg: '' };
let msgT = 0, pendingExport = false, rejLatch = 0, rejPulse = 0, threatT = 0;

const brainView = createBrainView(brain, 0.45);
brainView.root.position.set(1.25, 1.55, -1.7);
scene.add(brainView.root);

const eyes = createEyes(renderer, scene);
eyes.vrPlane.position.set(1.25, 0.85, -1.7); eyes.vrPlane.lookAt(0, 0.85, 0);
scene.add(eyes.vrPlane);

// ---------- действия и панели ----------
function toast(msg) { info.msg = msg; msgT = 3; $('toast').textContent = msg; $('toast').classList.add('show'); }
function reject() {
  rejPulse = 1; rejLatch = 1;
  if (state.femCount === 2) {               // отказывает та самка, что ближе к самцу (за ней он и ухаживает)
    const k = Math.hypot(fem2.x - male.x, fem2.z - male.z) < Math.hypot(fem.x - male.x, fem.z - male.z) ? 2 : 1;
    const mated = k === 1 ? state.cva : state.cva2, n = (brain.stats?.rejections ?? 0) + 1;
    return toast(mated ? `Отказала самка ${k} (с меткой cVA) · отказов ${n}`
      : `Отказала самка ${k} (без метки cVA): запаха нет, самцу почти нечего запомнить · отказов ${n}`);
  }
  if (!state.cva) { state.cva = 1; toast('Отказывает оплодотворённая самка: включена её метка cVA (самец учится именно на нём)'); }
  else toast(`Отказ самцу · ${(brain.stats?.rejections ?? 0) + 1}`);
}
function threat() { threatT = 0.5; toast('Угроза: рука резко надвигается на самца'); }
addEventListener('keydown', (e) => { if (e.code === 'KeyT') threat(); });
const tour = createTour(scene);
function toggleTour() { tour.toggle(brain.stats); toast(tour.active ? 'Экскурсия: 5 шагов, подсказка перед тобой' : 'Экскурсия выключена'); }
addEventListener('keydown', (e) => { if (e.code === 'KeyG') toggleTour(); });
const actions = {
  reject, threat, toggleTour, note: toast,
  toggleRec() { state.rec = !state.rec; if (state.rec) logger.start(); toast(state.rec ? 'Запись пошла' : `Запись остановлена · ${logger.rows.length} строк`); },
  exportCsv() {
    if (!logger.rows.length) return toast('Нет данных: сначала включите запись');
    if (renderer.xr.isPresenting) { pendingExport = true; return toast('Файл сохранится после выхода из VR'); }
    logger.download(); toast(`Экспорт: ${logger.rows.length} строк`);
  },
  setEyes(v) { state.eyes = v; $('eyes-label').hidden = !v; },
  setRole(v) {
    state.role = v;
    femFly.fade(v === 'female' && renderer.xr.isPresenting ? 0.18 : 1);
    if (v === 'female') {
      Object.assign(desk.s, { x: fem.x, z: fem.z, yaw: fem.yaw, dist: 1.7, pitch: 0.35 });
    } else {
      // обзор сверху на всю арену, чтобы видеть обеих мух
      Object.assign(desk.s, { x: 0, z: 0, dist: 3.6, pitch: 0.95, fp: false });
    }
    $('role-sub').textContent = v === 'exp'
      ? 'Вы — экспериментатор: переносите мух руками. Самцом по-прежнему управляет модель.'
      : 'Вы — самка. Самцом управляет модель подсети коннектома.';
    $('help-move').innerHTML = v === 'exp'
      ? '<b>мышь на мухе</b> перенести · <b>колесо на мухе</b> повернуть · мышь на полу камера · <b>WASD</b> сдвиг камеры'
      : '<b>WASD</b> движение · <b>мышь</b> (зажать) камера · <b>колесо</b> масштаб';
    toast(v === 'exp'
      ? (renderer.xr.isPresenting ? 'Экспериментатор: наведите луч на муху и зажмите курок (или щипок) - перенесите; стик - повернуть'
        : 'Экспериментатор: тащите муху мышью, колесо над мухой - повернуть; WASD двигает камеру')
      : 'Самка - это вы');
  },
  setSound(v) { state.sound = v; audio.setMuted(!v); },
  setFemCount(v) {
    state.femCount = v; fem2Fly.group.visible = v === 2; choice.t1 = choice.t2 = 0;
    if (v === 2) toast('Опыт с выбором: две самки. Отказывает та, что ближе к самцу. Счёт выбора - на панели');
  },
  resetChoice() { choice.t1 = choice.t2 = 0; toast('Счёт выбора сброшен'); },
};
const choice = { t1: 0, t2: 0 };              // сколько секунд самец ухаживал за самкой 1 и самкой 2
const rows = buildRows({ brain, state, actions });
const refreshHtml = mountHtml(rows, $('controls'), () => refreshHtml());
const vrPanel = createVRPanel(rows, () => info, () => refreshHtml());
vrPanel.mesh.position.set(-1.15, 1.35, -1.0); vrPanel.mesh.lookAt(0, 1.35, 0); vrPanel.mesh.visible = false;
scene.add(vrPanel.mesh);
const vrInput = createVRInput(renderer, scene, vrPanel, reject);

// ---------- мухи: положения (нужны раньше перетаскивания) ----------
const fem = { x: 0, z: 0.2, yaw: 0 };
const fem2 = { x: -1.0, z: -0.7, yaw: 1.2 };
const male = { x: 0.9, z: -0.6, h: 2.2, side: 1 };
const grab = createGrab({
  renderer, camera, dom: renderer.domElement, arenaR: R, enabled: () => state.role === 'exp',
  panelHit: (i) => vrInput.panelHit(i),
  bodies: {
    male: { get: () => male, set: (x, z) => { male.x = x; male.z = z; }, turn: (a) => { male.h += a; } },
    fem: { get: () => fem, set: (x, z) => { fem.x = x; fem.z = z; }, turn: (a) => { fem.yaw += a; } },
    fem2: { get: () => fem2, set: (x, z) => { fem2.x = x; fem2.z = z; }, turn: (a) => { fem2.yaw += a; },
            active: () => state.femCount === 2 },
  },
});
for (const m of Object.values(grab.markers)) scene.add(m);

const desk = createDesktopControls(renderer.domElement, R, {
  reject, eyes: () => { actions.setEyes(!state.eyes); refreshHtml(); }, mute: () => { actions.setSound(!state.sound); refreshHtml(); },
  grab: grab.mouse,
});
desk.s.x = 0; desk.s.z = 0.2;

// ---------- вход в VR ----------
const vrBtn = $('vrbtn');
if (navigator.xr) {
  navigator.xr.isSessionSupported('immersive-vr').then((ok) => {
    vrBtn.disabled = !ok; vrBtn.textContent = ok ? 'Войти в VR' : 'VR не поддерживается';
    if (!ok) vrBtn.title = 'Откройте страницу в браузере Meta Quest (нужен HTTPS или localhost)';
  }).catch(() => { vrBtn.textContent = 'VR недоступен'; });
}
vrBtn.onclick = async () => {
  audio.start();
  try {
    const session = await navigator.xr.requestSession('immersive-vr', { optionalFeatures: ['local-floor', 'bounded-floor', 'hand-tracking'] });
    await renderer.xr.setSession(session);
  } catch (e) { toast('Не удалось войти в VR: ' + e.message); }
};
renderer.xr.addEventListener('sessionstart', () => { femFly.fade(state.role === 'female' ? 0.18 : 1); vrPanel.mesh.visible = true; audio.start(); $('hud').classList.add('hidden'); });
renderer.xr.addEventListener('sessionend', () => {
  femFly.fade(1); vrPanel.mesh.visible = false; eyes.vrPlane.visible = false; $('hud').classList.remove('hidden');
  if (pendingExport) { pendingExport = false; logger.download(); toast('Экспорт выполнен'); }
});
for (const ev of ['pointerdown', 'keydown']) addEventListener(ev, () => audio.start(), { once: true });
$('panel-toggle').onclick = () => $('panel').classList.toggle('collapsed');

addEventListener('resize', () => {
  renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  eyes.layoutHud(innerWidth, innerHeight);
});
dispatchEvent(new Event('resize'));
refreshHtml();

// ---------- динамика ----------
let threatSrc = fem;
const flight = { on: false, t: 0, dur: 1.6, x0: 0, z0: 0, x1: 0, z1: 0, cool: 0 };
let spd = 0, prevFx = null, prevFz = 0, prevDist = null, rv = 0, rejCool = 0, t = 0, hudT = 0;
const clock = new THREE.Clock();
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const hold = { pos: V(0, 1, 0), fwd: V(0, 0, -1) };

renderer.setAnimationLoop((_, frame) => tick(frame));
function tick(frame, dtFixed) {
  const dt = dtFixed ?? Math.min(clock.getDelta(), 0.05); t += dt;
  const xr = renderer.xr.isPresenting;

  // 1. Положение самки. Роль «самка»: голова в VR, WASD на десктопе. Роль «экспериментатор»: самка стоит или
  //    медленно бродит, пока её не возьмут рукой; ваша голова/камера на мух не влияет.
  const asFemale = state.role === 'female';
  if (xr && frame) {
    const pose = frame.getViewerPose(renderer.xr.getReferenceSpace());
    if (pose) {
      const p = pose.transform.position, o = pose.transform.orientation;
      hold.pos.set(p.x, p.y, p.z); hold.fwd.set(0, 0, -1).applyQuaternion(new THREE.Quaternion(o.x, o.y, o.z, o.w));
      if (asFemale) { fem.x = p.x; fem.z = p.z; fem.yaw = Math.atan2(-hold.fwd.x, -hold.fwd.z); }
    }
  } else {
    desk.update(dt); desk.applyCamera(camera);
    if (asFemale) { fem.x = desk.s.x; fem.z = desk.s.z; fem.yaw = desk.s.yaw; }
    hold.pos.copy(camera.position); camera.getWorldDirection(hold.fwd);
  }
  grab.update(dt);
  const wander = (f) => {                                          // медленное блуждание, как в опыте на арене
    f.yaw += (Math.random() - 0.5) * 2.4 * Math.sqrt(dt);
    f.x += -Math.sin(f.yaw) * 0.12 * dt; f.z += -Math.cos(f.yaw) * 0.12 * dt;
    const r = Math.hypot(f.x, f.z), lim = 0.9 * R;
    if (r > lim) { f.x *= lim / r; f.z *= lim / r; f.yaw += Math.PI; }
  };
  if (!asFemale && state.femWander && !grab.isHeld('fem')) wander(fem);
  const two = state.femCount === 2;
  if (two && state.femWander && !grab.isHeld('fem2')) wander(fem2);   // вторая самка - всегда «чужая»
  if (prevFx !== null && dt > 0) {
    const raw = Math.hypot(fem.x - prevFx, fem.z - prevFz) / R / dt;
    spd += (raw - spd) * (1 - Math.exp(-dt / 0.15));
  }
  prevFx = fem.x; prevFz = fem.z;

  // 2. Геометрия «самка относительно самца»
  const dx = fem.x - male.x, dz = fem.z - male.z;
  const fx = -Math.sin(male.h), fz = -Math.cos(male.h);          // вперёд
  const bearing = Math.atan2(dx * fz - dz * fx, dx * fx + dz * fz); // + = слева (левый вектор = (fz, -fx))
  const dist = Math.hypot(dx, dz) / R;
  const d2x = fem2.x - male.x, d2z = fem2.z - male.z;
  const bearing2 = Math.atan2(d2x * fz - d2z * fx, d2x * fx + d2z * fz), dist2 = Math.hypot(d2x, d2z) / R;
  const near2 = two && dist2 < dist;                                // ближняя к самцу самка - вторая
  if (prevDist !== null && dt > 0) rv += ((dist - prevDist) / dt - rv) * (1 - Math.exp(-dt / 0.12));
  prevDist = dist;
  rejCool -= dt;
  if (xr && asFemale && rv > 0.9 && dist < 0.7 && rejCool <= 0) { reject(); rejCool = 3; }   // резкий отход = отказ

  // 3. Мозг
  // надвигающийся объект для глаз самца: резкое приближение самки/руки или кнопка «Угроза» (стимул, не поведение)
  threatT = Math.max(0, threatT - dt);
  let loom = Math.max(threatT > 0 ? 1 : 0, asFemale && dist < 0.5 ? Math.min(1, Math.max(0, (-rv - 0.6) / 0.8)) : 0);
  let loomBearing = bearing;
  const hl = xr ? grab.handLoom(dt, male) : null;                 // взмах рукой на самца - с той стороны, где рука
  threatSrc = fem;
  if (hl && hl.v > loom) {
    loom = hl.v; threatSrc = { x: hl.x, z: hl.z };
    const hx = hl.x - male.x, hz = hl.z - male.z;
    loomBearing = Math.atan2(hx * fz - hz * fx, hx * fx + hz * fz);
  }
  const females = [{ bearing, distance: dist, cva: state.cva }];
  if (two) females.push({ bearing: bearing2, distance: dist2, cva: state.cva2 });
  brain.setInput({ femaleBearing: bearing, femaleDistance: dist, femaleSpeed: spd, cva: state.cva, females,
                   rejection: rejPulse, loom, loomBearing });
  rejPulse = 0;
  brain.step(dt);
  const out = brain.outputs();

  // 4. Движение самца: ходьба - из нейронов (DNa, DNg); взлёт решает гигантское волокно (DNp01),
  //    траектория полёта - анимация (модели управления полётом по коннектому пока нет ни у кого)
  flight.cool = Math.max(0, flight.cool - dt);
  const maleHeld = grab.isHeld('male');
  if (maleHeld) flight.on = false;                                  // в руке: мозг работает, но ходить и взлетать нельзя
  if (!maleHeld && !flight.on && out.takeoff && flight.cool <= 0) {
    const away = Math.atan2(male.x - threatSrc.x, male.z - threatSrc.z);   // прочь от угрозы (самка или рука)
    let x1 = male.x + Math.sin(away) * 0.6 * R, z1 = male.z + Math.cos(away) * 0.6 * R;
    const rr = Math.hypot(x1, z1), lim2 = 0.85 * R; if (rr > lim2) { x1 *= lim2 / rr; z1 *= lim2 / rr; }
    Object.assign(flight, { on: true, t: 0, x0: male.x, z0: male.z, x1, z1 });
    male.h = Math.atan2(-(x1 - male.x), -(z1 - male.z));
    toast('Гигантское волокно сработало: самец взлетел');
  }
  if (flight.on) {
    flight.t += dt; const u = Math.min(1, flight.t / flight.dur);
    male.x = flight.x0 + (flight.x1 - flight.x0) * u; male.z = flight.z0 + (flight.z1 - flight.z0) * u;
    if (u >= 1) { flight.on = false; flight.cool = 2; }
  } else if (!maleHeld) {
    male.h += out.turn * 4 * dt;
    const v = out.forward * 0.8 * R;
    male.x += -Math.sin(male.h) * v * dt; male.z += -Math.cos(male.h) * v * dt;
    const r = Math.hypot(male.x, male.z), lim = 0.93 * R;
    if (r > lim) { male.x *= lim / r; male.z *= lim / r; }
    if (r > 0.82 * R) male.h += wrapPi(Math.atan2(male.x, male.z) - male.h) * Math.min(1, 3 * dt);  // повернуть от стенки
  }
  const flyH = flight.on ? Math.sin(Math.PI * Math.min(1, flight.t / flight.dur)) * 0.7 : 0;

  const bNear = near2 ? bearing2 : bearing;
  if (Math.abs(bNear) > 0.15) male.side = Math.sign(bNear);       // крыло ближе к самке (с гистерезисом)
  const vib = Math.max(out.pulse, out.sine), ext = out.wingExt;
  maleFly.group.position.set(male.x, flyH, male.z); maleFly.group.rotation.y = male.h;
  maleFly.animate(dt, maleHeld ? 1 : out.forward); maleFly.setGlow(out.arousal, 0xff4d6d);   // в руке - перебирает ногами
  if (flight.on) maleFly.setWings(1, 1, 1, t);                    // в полёте машут оба крыла
  else maleFly.setWings(male.side > 0 ? ext : 0, male.side > 0 ? 0 : ext, vib, t);
  femFly.group.position.set(fem.x, 0, fem.z); femFly.group.rotation.y = fem.yaw;
  femFly.animate(dt, xr || !asFemale ? Math.min(1, spd * 3) : desk.s.moving);
  if (two) { fem2Fly.group.position.set(fem2.x, 0, fem2.z); fem2Fly.group.rotation.y = fem2.yaw; fem2Fly.animate(dt, state.femWander ? 0.3 : 0); }
  // подписи: номер и статус самки; в роли «самка» над вами подписи нет
  const tag = (m) => (m ? 'с меткой cVA' : 'без метки cVA');
  lab1.sp.visible = two && !(asFemale && xr); lab2.sp.visible = two;
  lab1.set(`1 · ${tag(state.cva)}${asFemale ? ' · вы' : ''}`, state.cva ? '#a78bfa' : '#4ade80'); lab1.sp.position.set(fem.x, 0.55, fem.z);
  lab2.set(`2 · ${tag(state.cva2)}`, state.cva2 ? '#a78bfa' : '#4ade80'); lab2.sp.position.set(fem2.x, 0.55, fem2.z);
  // счёт выбора: то же правило, что индекс ухаживания в статье (ближе 0.3 и впереди ±60°, или крыло раскрыто)
  if (two && !flight.on) {
    const court = (d, b) => (d < 0.3 && Math.abs(b) < Math.PI / 3) || (out.wingExt > 0.3 && d < 0.6);
    const c1 = court(dist, bearing), c2 = court(dist2, bearing2);
    if (c1 && (!c2 || dist <= dist2)) choice.t1 += dt; else if (c2) choice.t2 += dt;
  }

  // 5. Звук, визуализация мозга, VR-панель
  const mpos = { x: male.x, z: male.z };
  audio.update(out, mpos, hold.pos, hold.fwd, V(0, 1, 0));
  tour.update(dt, { dist, bearing, out, stats: brain.stats, flying: flight.on, mode: state.mode }, hold.pos, hold.fwd);
  arena.update(t);
  brainView.update(dt, t, xr ? 800 : 0.866 * innerHeight * renderer.getPixelRatio());
  if (xr) { vrInput.update(dt); vrPanel.update(dt); }

  // 6. Показания, запись
  if (msgT > 0 && (msgT -= dt) <= 0) { info.msg = ''; $('toast').classList.remove('show'); }
  info.arousal = out.arousal; info.dist = near2 ? dist2 : dist;
  info.song = out.pulse + out.sine < 0.08 ? 'нет' : out.pulse > out.sine * 1.8 ? 'импульсная' : out.sine > out.pulse * 1.8 ? 'синусоидальная' : 'смешанная';
  if (state.rec) {
    logger.tick(dt, { fx: fem.x / R, fy: fem.z / R, fspeed: spd, mx: male.x / R, my: male.z / R, mh: Math.atan2(-Math.cos(male.h), -Math.sin(male.h)),
      out, opto: state.opto, mode: state.mode, cva: state.cva, rejection: rejLatch, levels: brain.levels ?? brainView.levels });
    rejLatch = 0;
  } else rejLatch = 0;
  if ((hudT += dt) > 0.1) {
    hudT = 0;
    $('ro-bar').style.width = (out.arousal * 100).toFixed(0) + '%';
    $('ro-ar').textContent = out.arousal.toFixed(2);
    const dN = near2 ? dist2 : dist;
    $('ro-dist').textContent = `${dN.toFixed(2)} ед. · ${(dN * 200).toFixed(0)} см${two ? (near2 ? ' (самка 2)' : ' (самка 1)') : ''}`;
    const tt = choice.t1 + choice.t2;
    info.choice = two ? (tt > 0.5 ? `1: ${(100 * choice.t1 / tt).toFixed(0)}% · 2: ${(100 * choice.t2 / tt).toFixed(0)}% (${tt.toFixed(0)} с)` : 'ещё не ухаживал') : '';
    $('ro-choice-row').hidden = !two; $('ro-choice').textContent = info.choice;
    $('ro-song').textContent = info.song; $('ro-wing').textContent = (out.wingExt * 90).toFixed(0) + '°';
    if (brain.stats) {
      $('ro-rej').textContent = brain.stats.rejections;
      $('ro-p1song').textContent = (brain.stats.p1 * 100).toFixed(1) + '%';   // P1 при кнопке «Вкл» = 100%
      $('ro-mem').textContent = (brain.stats.drift * 100).toFixed(1) + '%';
      $('ro-avoid').textContent = state.cva ? '×' + (brain.stats.avoid / brain.ref.avoid).toFixed(1) : '—';
    }
    $('rec-dot').hidden = !state.rec; refreshHtml();
  }

  // 7. Глаза самца и финальный рендер
  if (state.eyes) {
    const head = maleFly.group.localToWorld(V(0, 0.12, -0.2));
    eyes.render(head, male.h);
  }
  eyes.vrPlane.visible = xr && state.eyes;
  if (dtFixed !== undefined) return;                                 // отладочный прогон: без отрисовки
  renderer.render(scene, camera);
  if (!xr && state.eyes) eyes.renderHud();
}

// отладка: прогнать sec секунд модельного времени без анимации (для проверок при скрытой вкладке; лучше с ?worker=0)
const simulate = (sec, dt = 0.05) => { for (let k = 0; k < sec / dt; k++) tick(null, dt); };
window.__app = { brain, state, male, fem, fem2, choice, renderer, scene, camera, logger, desk, actions, grab, simulate };
