'use strict';
(() => {
  const root = document.documentElement;
  const $ = id => document.getElementById(id);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- режимы: меняют небо, свет и цвет страницы ---------- */
  const MODES = ['standard', 'game', 'max'];
  const NOTES = {
    standard: 'Освобождает память. Программы не\u00a0закрывает.',
    game: 'Закрывает фон. Остаются игра, Discord, Steam и\u00a0драйверы.',
    max: 'Закрывает всё, кроме Windows. Даже игру и\u00a0Discord.'
  };
  const THEME = { standard: '#1757c2', game: '#0a143e', max: '#56295f' };
  const note = $('modeNote'), again = $('again'), sky = $('sky'), heroMem = $('heroMem');
  const START_NOTE = note.textContent;
  const radios = [...document.querySelectorAll('.mode')];
  const procs = [...sky.querySelectorAll('.proc')];
  const themeMeta = document.querySelector('meta[name="theme-color"]');
  const SYSTEM = 4; // ГБ занимает сама Windows в примере
  const TRIMMED = 11.8; // ГБ после «Стандартного» в примере

  // вечер и закат догружаются после первого экрана
  const big = innerWidth * devicePixelRatio > 1700 ? 2880 : 1600;
  const loadHills = () => document.querySelectorAll('img[data-hill]').forEach(img => {
    if (img.src) return;
    img.src = `assets/images/hill-${img.dataset.hill}-${big}.webp`;
    img.decode().then(() => { img.classList.add('ok'); img.parentElement.dispatchEvent(new Event('hill-ready')); }, () => {});
  });
  root.classList.add('hills');
  if (document.readyState === 'complete') loadHills(); else addEventListener('load', () => setTimeout(loadHills, 300));

  let memRun = 0;
  function memTo(to) {
    const from = parseFloat(heroMem.textContent.replace(',', '.')), t0 = performance.now(), run = ++memRun;
    const put = v => { heroMem.textContent = v.toFixed(1).replace('.', ','); };
    if (reduce) { put(to); return; }
    const tick = t => {
      if (run !== memRun) return;
      const k = Math.min(1, Math.max(0, (t - t0) / 1500));
      put(from + (to - from) * (1 - Math.pow(1 - k, 3)));
      if (k < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
  const skyMem = () => SYSTEM + procs.filter(el => !el.classList.contains('gone')).reduce((a, el) => a + +el.dataset.gb, 0);
  // «Игровой» оставляет помеченные процессы, «Максимум» убирает всё, «Стандартный» никого не закрывает
  function setSky(mode) {
    const keep = el => !mode || mode === 'standard' || (mode === 'game' && el.dataset.keep === 'game');
    procs.forEach((el, n) => { el.style.setProperty('--d', n * 35 + 'ms'); el.classList.toggle('gone', !keep(el)); });
    sky.classList.toggle('light', mode === 'standard');
    memTo(mode === 'standard' ? TRIMMED : skyMem());
    again.hidden = !mode || mode === 'standard';
  }
  procs.forEach(el => el.addEventListener('click', () => { el.style.setProperty('--d', '0ms'); el.classList.add('gone'); memTo(skyMem()); again.hidden = false; }));

  function setNote(text) {
    if (note.textContent === text) return;
    note.classList.add('swap');
    setTimeout(() => { note.textContent = text; note.classList.remove('swap'); }, 180);
  }
  function paint(mode) {
    loadHills();
    root.dataset.mode = mode;
    themeMeta.content = THEME[mode];
  }
  function setMode(mode) {
    if (!MODES.includes(mode)) return;
    radios.forEach(r => { const on = r.dataset.mode === mode; r.setAttribute('aria-checked', String(on)); r.tabIndex = on ? 0 : -1; });
    setNote(NOTES[mode]);
    setSky(mode);
    paint(mode);
  }
  again.addEventListener('click', () => {
    radios.forEach((r, i) => { r.setAttribute('aria-checked', 'false'); r.tabIndex = i ? -1 : 0; });
    setNote(START_NOTE);
    setSky('');
    paint('standard');
    radios[0].focus({ preventScroll: true });
  });
  radios.forEach(r => r.addEventListener('click', () => setMode(r.dataset.mode)));

  // стрелки внутри группы: режимы и вкладки
  const arrows = (group, items, pick) => group.addEventListener('keydown', e => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    const i = (items.indexOf(document.activeElement) + step + items.length) % items.length;
    pick(items[i]);
    items[i].focus();
  });
  arrows(document.querySelector('.modes'), radios, r => setMode(r.dataset.mode));

  /* ---------- скриншоты Pulse ---------- */
  const CAPS = {
    home: ['Обзор', 'Память, процессы и\u00a0железо на\u00a0одном экране. Отсюда\u00a0же запускается очистка.'],
    check: ['Проверка ПК', 'Pulse сам находит, что отнимает FPS, и\u00a0исправляет по\u00a0вашей кнопке.'],
    opt: ['Оптимизация', '57 настроек за\u00a0один запуск: диск, сеть, службы, питание процессора. «Максимум» добавляет ещё\u00a010.']
  };
  const tabs = [...document.querySelectorAll('.tab')], shot = $('shot'), cap = $('cap'), pane = $('pane');
  function openTab(tab) {
    const page = tab.id.replace('tab-', '');
    tabs.forEach(t => { const on = t === tab; t.setAttribute('aria-selected', String(on)); t.tabIndex = on ? 0 : -1; });
    pane.setAttribute('aria-labelledby', tab.id);
    cap.textContent = CAPS[page][1];
    shot.alt = `Окно Pulse, экран «${CAPS[page][0]}»`;
    shot.src = `assets/images/app/${page}.webp`;
  }
  tabs.forEach(t => t.addEventListener('click', () => openTab(t)));
  arrows(document.querySelector('.tabs'), tabs, openTab);

  /* ---------- журнал «Вернуть как было» ---------- */
  const rows = [...document.querySelectorAll('#journal li')], all = $('jAll');
  const isOn = li => !li.classList.contains('off');
  const setRow = (li, on) => { li.classList.toggle('off', !on); li.querySelector('.j-btn').textContent = on ? 'Вернуть' : 'Применить'; };
  const sync = () => {
    const n = rows.filter(isOn).length;
    $('jCount').textContent = `Применено ${n} из\u00a0${rows.length}`;
    all.textContent = n ? 'Вернуть как было' : 'Применить снова';
  };
  rows.forEach(li => li.querySelector('.j-btn').addEventListener('click', () => { setRow(li, !isOn(li)); sync(); }));
  all.addEventListener('click', () => {
    const on = !rows.some(isOn);
    rows.forEach((li, i) => setTimeout(() => { setRow(li, on); if (i === rows.length - 1) sync(); }, reduce ? 0 : i * 70));
  });

  /* ---------- режим из адреса: ?mode=game ---------- */
  const q = new URLSearchParams(location.search).get('mode');
  if (q) setMode(q);

  /* ---------- версия, размер и дата из GitHub Releases ---------- */
  const set = (id, text) => { const el = $(id); if (el && text) el.textContent = text; };
  fetch('https://api.github.com/repos/skywhyelo-lab/Plus/releases/latest')
    .then(r => (r.ok ? r.json() : null))
    .then(rel => {
      if (!rel) return;
      const asset = (rel.assets || []).find(a => a.name === 'Pulse.exe');
      const version = String(rel.tag_name || '').replace(/^v/i, '');
      if (!/^[0-9][0-9A-Za-z.+-]{0,39}$/.test(version)) return;
      set('relVersion', version);
      if (!asset) return;
      const d = new Date(asset.updated_at || rel.published_at);
      set('relSize', `${Math.round(asset.size / 1048576)} МБ`);
      if (!Number.isNaN(d.getTime())) set('relDate', d.toLocaleDateString('ru-RU'));
      if (asset.digest) {
        set('relHash', String(asset.digest).replace(/^sha256:/, ''));
        $('relHashRow').hidden = false;
      }
    })
    .catch(() => { /* оффлайн или лимит API: остаются значения из разметки */ });
})();
