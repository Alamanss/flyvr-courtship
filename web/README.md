# VR-стенд поведения дрозофилы (WebXR, three.js)

Вы играете самку дрозофилы в круглой арене. Самцом управляет модель мозга (сейчас заглушка `brain_stub.js`, позже — подсеть коннектома в `brain.js`). Без сборки: чистые ES-модули, three.js 0.170.0 с CDN (importmap в `index.html`, нужен интернет).

## Запуск на десктопе
```bash
cd "D:/Claude codes/flyvr/web"
python -m http.server 8000
```
Откройте http://localhost:8000. Управление: WASD — ходьба, мышь (зажать) — камера, колесо — масштаб, Пробел — отказать, C — вид от первого лица, E — глаза самца, M — звук. Справа панель оптогенетики, запись и экспорт CSV.

## Quest (Meta Browser)
WebXR работает только с HTTPS или с `localhost`.
1. **USB + adb** (проще всего): включите режим разработчика, подключите Quest, затем
   `adb reverse tcp:8000 tcp:8000`, запустите сервер на ПК и откройте на Quest `http://localhost:8000`, нажмите «Войти в VR».
2. **Vercel**: из папки `web` выполните `vercel --prod` (статический сайт, сборка не нужна) и откройте выданный HTTPS-адрес.

В VR: слева плавающая панель (луч контроллера + триггер, щипок рукой или тычок пальцем), справа облако нейронов. Сжатие рукояти (grip) или резкий отход от самца = «Отказать». Экспорт CSV в VR откладывается до выхода из VR (браузер не умеет скачивать внутри сессии).

## Интерфейс мозга (`brain.js` должен экспортировать `Brain`)
`await Brain.load(url)`, `setInput({femaleBearing, femaleDistance, femaleSpeed, cva, rejection})`, `setOpto(группа, -1|0|1)`, `setMode('naive'|'trained')`, `step(dt)`, `outputs()` → `{turn, forward, wingExt, pulse, sine, arousal}`, `groups()` → `[{name,label,color,idx}]`, `activity` (Float32Array N), `positions` (Float32Array N*3 в [-1,1]).
Подмена: заменить содержимое `brain.js`. Облако и панель строятся из `groups()`; рёбра пути LC10a→P1/pC1→DN→pIP10→Song_VNC рисуются, если такие имена групп есть.

## CSV
10 Гц: `t`, положение самки `female_x/female_y` (единицы арены, радиус 1; y = мировая Z), `female_speed`, `male_x/male_y/male_heading` (рад, направление в плоскости x,y), выходы мозга, `opto_*`, `mode`, `cva`, `rejection` (1 в строке, если был отказ), средняя активность `act_*`.

## Файлы
`main.js` цикл и сцена · `fly.js` модель мухи · `arena.js` арена · `brainview.js` облако нейронов · `audio.js` песня (WebAudio, HRTF) · `controls.js` описание панели (общее для HTML и VR) · `vrpanel.js` VR-панель и ввод · `eyes.js` мозаика «глаза самца» · `desktop.js` управление · `logger.js` запись.
