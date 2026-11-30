// Единое описание панели управления: из него строятся и HTML-кнопки (десктоп), и холст VR-панели.
// Строка: {head} — заголовок; иначе {label?, color?, options:[[value,text|fn,tone?]], get(), set(v)}.

const TRI_TONE = { '-1': '#ff5c7a', '0': '#6f8aa0', '1': '#4ade80' };

export function buildRows({ brain, state, actions }) {
  const rows = [{ head: 'Оптогенетика' }];
  for (const g of brain.groups()) {
    rows.push({
      label: g.label, color: g.color,
      options: [[-1, 'Выкл', TRI_TONE[-1]], [0, 'Норма', TRI_TONE[0]], [1, 'Вкл', TRI_TONE[1]]],
      get: () => state.opto[g.name] ?? 0,
      set: (v) => {
        state.opto[g.name] = v; brain.setOpto(g.name, v);
        if (g.name === 'cvaP1' && v === -1) actions.note?.('DC1 выключены: запах оплодотворённой самки почти перестаёт «заводить» P1 — как у живых самцов');
      },
    });
  }
  rows.unshift({ options: [['g', 'Экскурсия: 5 шагов с подсказками  (G)', '#4fd1ff']], get: () => null, set: () => actions.toggleTour(), accent: '#4fd1ff' });
  rows.push({ head: 'Эксперимент' });
  rows.push({ label: 'Роль', options: [['female', 'Я — самка'], ['exp', 'Экспериментатор (руки)']],
    get: () => state.role, set: (v) => actions.setRole(v) });
  rows.push({ label: 'Самок', options: [[1, 'Одна'], [2, 'Две (выбор)']], get: () => state.femCount, set: (v) => actions.setFemCount(v) });
  rows.push({ label: 'Свободные самки', options: [[0, 'Стоят'], [1, 'Бродят']],
    get: () => state.femWander, set: (v) => { state.femWander = v; } });
  rows.push({ label: 'Мозг', options: [['lite', 'Лёгкий · 7 тыс.'], ['full', 'Полный · 40 тыс.']],
    get: () => (new URLSearchParams(location.search).get('net') === 'full' ? 'full' : 'lite'),
    set: (v) => { location.search = v === 'full' ? '?net=full' : ''; } });
  rows.push({ label: 'Самец', options: [['naive', 'Наивный'], ['trained', 'Обученный']], get: () => state.mode, set: (v) => { state.mode = v; brain.setMode(v); } });
  rows.push({ label: 'Самка 1', options: [[1, 'С меткой cVA'], [0, 'Без метки cVA']], get: () => state.cva, set: (v) => { state.cva = v; } });
  rows.push({ label: 'Самка 2', options: [[1, 'С меткой cVA'], [0, 'Без метки cVA']], get: () => state.cva2, set: (v) => { state.cva2 = v; } });
  rows.push({ options: [['x', () => (state.femCount === 2 ? 'Отказ от ближней к самцу самки  (Пробел)' : 'Отказать самцу  (Пробел)'), '#ff5c7a'],
                        ['c', 'Сбросить счёт выбора']],
    get: () => null, set: (v) => (v === 'x' ? actions.reject() : actions.resetChoice()), accent: '#ff5c7a' });
  rows.push({ options: [['t', 'Угроза: махнуть на самца  (T)', '#e5f06a']], get: () => null, set: () => actions.threat(), accent: '#e5f06a' });
  rows.push({
    options: [['rec', () => (state.rec ? '■ Стоп записи' : '● Запись'), '#ff5c7a'], ['exp', 'Экспорт CSV']],
    get: () => (state.rec ? 'rec' : null), set: (v) => (v === 'rec' ? actions.toggleRec() : actions.exportCsv()),
  });
  rows.push({ label: 'Глаза самца  (E)', options: [[0, 'Выкл'], [1, 'Вкл']], get: () => (state.eyes ? 1 : 0), set: (v) => actions.setEyes(!!v) });
  rows.push({ label: 'Звук  (M)', options: [[1, 'Вкл'], [0, 'Выкл']], get: () => (state.sound ? 1 : 0), set: (v) => actions.setSound(!!v) });
  return rows;
}

const txt = (l) => (typeof l === 'function' ? l() : l);

/** Строит HTML-панель в root, возвращает refresh() */
export function mountHtml(rows, root, onChange) {
  const btns = [];
  const el = (tag, cls) => { const e = document.createElement(tag); if (cls) e.className = cls; return e; };
  for (const row of rows) {
    if (row.head) { const h = el('h3'); h.textContent = row.head; root.append(h); continue; }
    const div = el('div', 'row' + (row.label ? '' : ' full'));
    if (row.label) {
      const l = el('span', 'lbl'); l.textContent = row.label;
      if (row.color) l.style.setProperty('--c', row.color);
      div.append(l);
    }
    const opts = el('div', 'opts');
    for (const [v, text, tone] of row.options) {
      const b = el('button'); if (tone) b.style.setProperty('--tone', tone);
      b.onclick = () => { row.set(v); onChange(); };
      opts.append(b); btns.push({ b, row, v, text });
    }
    div.append(opts); root.append(div);
  }
  return function refresh() {
    for (const { b, row, v, text } of btns) {
      const t = txt(text); if (b.textContent !== t) b.textContent = t;
      b.classList.toggle('on', row.get() === v);
    }
  };
}
