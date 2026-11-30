// Режим «Экскурсия»: пять шагов с подсказками. Шаг засчитывается сам, когда в мозге самца
// происходит нужное событие (поворот, песня, взлёт, память). Подсказка - 3D-табличка, видна и в шлеме.
import * as THREE from 'three';

const STEPS = [
  { title: '1 / 5 · Он тебя видит',
    text: 'Подойди к самцу сбоку. Его глазные нейроны LC10a передают сигнал\nнейронам поворота DNa — и он сам повернётся к тебе.',
    done: (m) => m.dist < 0.45 && Math.abs(m.bearing) < 0.35 && m.t > 2 },
  { title: '2 / 5 · Включи интерес',
    text: 'В панели: «P1 — запуск интереса к самке» → «Вкл».\nP1 включит pIP10, а он — генератор песни в брюшном узле.',
    done: (m) => m.out.pulse + m.out.sine > 0.3 && m.out.wingExt > 0.5 },
  { title: '3 / 5 · Угроза',
    text: 'Верни P1 в «Норма». Теперь резко шагни на самца\n(или клавиша T): детекторы LPLC2/LC4 → гигантское волокно → взлёт.',
    done: (m) => m.flying },
  { title: '4 / 5 · Научи его',
    text: 'Отказывай самцу (Пробел, кнопка или резкий шаг назад) 8 раз.\nДофамин aSP13 меняет связи в грибовидном теле — это память.',
    done: (m) => m.rejSinceStep >= 8 },
  { title: '5 / 5 · Сравни',
    text: 'Переключи «Самец: Наивный / Обученный».\nОбученный реже подходит к самке с запахом cVA — так же, как живые мухи.',
    done: (m) => m.modeSwitches >= 2 },
];

function makeBoard() {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 300;
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 0.47),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthTest: false }));
  mesh.renderOrder = 10;
  return { c, tex, mesh };
}

function draw(b, title, text, progress, doneFlash) {
  const g = b.c.getContext('2d');
  g.clearRect(0, 0, 1024, 300);
  g.fillStyle = 'rgba(8,14,20,0.86)'; g.strokeStyle = doneFlash ? '#4ade80' : '#4fd1ff'; g.lineWidth = 4;
  g.beginPath(); g.roundRect(4, 4, 1016, 292, 26); g.fill(); g.stroke();
  g.fillStyle = doneFlash ? '#4ade80' : '#4fd1ff'; g.font = '600 44px "Segoe UI", system-ui, sans-serif';
  g.fillText(doneFlash ? '✓ ' + title : title, 36, 70);
  g.fillStyle = '#d7e9f2'; g.font = '32px "Segoe UI", system-ui, sans-serif';
  text.split('\n').forEach((l, i) => g.fillText(l, 36, 130 + i * 44));
  g.fillStyle = '#1c3542'; g.fillRect(36, 250, 952, 10);
  g.fillStyle = '#4fd1ff'; g.fillRect(36, 250, 952 * progress, 10);
  b.tex.needsUpdate = true;
}

export function createTour(scene) {
  const b = makeBoard();
  b.mesh.position.set(0, 1.75, -1.6);
  b.mesh.visible = false;
  scene.add(b.mesh);
  let on = false, i = 0, t = 0, flash = 0, rej0 = 0, modeSwitches = 0, lastMode = null;

  const api = {
    get active() { return on; },
    start(stats) { on = true; i = 0; t = 0; flash = 0; rej0 = stats?.rejections ?? 0; modeSwitches = 0; lastMode = null;
      b.mesh.visible = true; draw(b, STEPS[0].title, STEPS[0].text, 0, false); },
    stop() { on = false; b.mesh.visible = false; },
    toggle(stats) { on ? api.stop() : api.start(stats); },
    // m: { dist, bearing, out, stats, flying, mode }
    update(dt, m, eyePos, eyeFwd) {
      if (!on) return;
      t += dt;
      if (lastMode !== null && m.mode !== lastMode) modeSwitches++;
      lastMode = m.mode;
      // табличка всегда перед пользователем, чуть выше взгляда (eyePos/eyeFwd - голова в VR или камера на ПК)
      const f = eyeFwd.clone().normalize();
      const up = new THREE.Vector3(0, 1, 0).addScaledVector(f, -f.y);          // «вверх» поперёк взгляда
      if (up.lengthSq() < 1e-6) up.set(0, 0, -1); up.normalize();
      const target = eyePos.clone().addScaledVector(f, 1.5).addScaledVector(up, 0.32);
      b.mesh.position.lerp(target, Math.min(1, dt * 3)); b.mesh.lookAt(eyePos);
      if (flash > 0) {
        flash -= dt;
        if (flash <= 0) {
          i++; t = 0; rej0 = m.stats?.rejections ?? 0; modeSwitches = 0;
          if (i >= STEPS.length) {
            draw(b, 'Экскурсия пройдена', 'Всё, что ты видел, сделали нейроны мозга самца\n(карта MaleCNS), а не заранее написанные правила.', 1, true);
            setTimeout(() => api.stop(), 6000); flash = 0; i = STEPS.length; return;
          }
          draw(b, STEPS[i].title, STEPS[i].text, i / STEPS.length, false);
        }
        return;
      }
      if (i >= STEPS.length) return;
      const s = STEPS[i];
      const ctx = { ...m, t, rejSinceStep: (m.stats?.rejections ?? 0) - rej0, modeSwitches };
      if (s.done(ctx)) { flash = 1.5; draw(b, s.title, s.text, (i + 1) / STEPS.length, true); }
    },
  };
  return api;
}
