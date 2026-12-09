(() => {
  'use strict';

  const TOKEN = document.querySelector('meta[name="basis-token"]').content;
  const MAIN = /.\.(pdf|docx|tex|html?|nxml)$/i;
  const DOCUMENT = /.\.(pdf|docx|tex|html?|nxml|zip|gz|tar|tgz|tbz2|txz|tar\.bz2|tar\.xz)$/i;
  const DATA = /\.(csv|tsv|tab|rda|rdata|rds|json|xlsx|xlsm|xls|ods|dta|sav|zsav|por)$/i;
  const CODE = /\.(py|ipynb|r|rmd|qmd|m|jl|do|sas|sh|sql|stan|c|cpp|java|js|ts|go|rs)$/i;
  const SKIPPED = /^(\.|__MACOSX$|__pycache__$|node_modules$|Thumbs\.db$|desktop\.ini$)/i;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  const still =
    new URLSearchParams(location.search).has('quieto') ||
    matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.documentElement.classList.toggle('still', still);
  const transition = (fn) => {
    if (!document.startViewTransition || still) return fn();
    document.startViewTransition(fn).ready.catch(() => {});
  };
  const inField = (e) =>
    e.target.closest('input, textarea, select, [contenteditable]') || e.metaKey || e.ctrlKey || e.altKey;

  const EN = basisLang === 'en';
  const formats = {};
  const num = (x, d = 0) =>
    (formats[d] ||= new Intl.NumberFormat(basisLocale, {
      minimumFractionDigits: d,
      maximumFractionDigits: d,
    })).format(x);
  const usd = (x) =>
    x > 0 && x < 0.01 ? L('menos de 0,01\u00a0USD', 'under 0.01\u00a0USD') : `${num(x, 2)}\u00a0USD`;
  const secs = (x) => {
    x = Math.max(0, Math.round(x));
    if (x < 60) return `${x}\u00a0s`;
    const m = Math.floor(x / 60),
      r = x % 60;
    return r ? `${m}\u00a0min ${r}\u00a0s` : `${m}\u00a0min`;
  };
  const size = (b) => (b < 1e6 ? `${Math.max(1, Math.round(b / 1e3))} kB` : `${num(b / 1e6, 1)} MB`);
  const esc = (s) =>
    String(s ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
  const halves = (full) => {
    const m = String(full).match(/^(.*?)\s*\((.*)\)$/);
    return m ? { es: m[1], en: m[2], full } : { es: full, en: '', full };
  };
  const now = () => Date.now() / 1000;

  const WORDS = EN
    ? [
        'zero',
        'one',
        'two',
        'three',
        'four',
        'five',
        'six',
        'seven',
        'eight',
        'nine',
        'ten',
        'eleven',
        'twelve',
        'thirteen',
        'fourteen',
        'fifteen',
        'sixteen',
        'seventeen',
        'eighteen',
        'nineteen',
        'twenty',
        'twenty-one',
        'twenty-two',
        'twenty-three',
        'twenty-four',
        'twenty-five',
        'twenty-six',
        'twenty-seven',
        'twenty-eight',
        'twenty-nine',
        'thirty',
      ]
    : [
        'cero',
        'uno',
        'dos',
        'tres',
        'cuatro',
        'cinco',
        'seis',
        'siete',
        'ocho',
        'nueve',
        'diez',
        'once',
        'doce',
        'trece',
        'catorce',
        'quince',
        'dieciséis',
        'diecisiete',
        'dieciocho',
        'diecinueve',
        'veinte',
        'veintiuno',
        'veintidós',
        'veintitrés',
        'veinticuatro',
        'veinticinco',
        'veintiséis',
        'veintisiete',
        'veintiocho',
        'veintinueve',
        'treinta',
      ];
  const word = (n, fem = false) => {
    let w = WORDS[n] ?? String(n);
    if (!EN && /uno$/.test(w)) w = w.replace(/uno$/, fem ? 'una' : 'un');
    return w;
  };
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const pl = (n, one, many) => (n === 1 ? one : many);
  const REC = EN
    ? {
        aceptar: ['acceptance', 'acceptances'],
        revision_menor: ['minor revision', 'minor revisions'],
        revision_mayor: ['major revision', 'major revisions'],
        rechazar: ['rejection', 'rejections'],
      }
    : {
        aceptar: ['aceptación', 'aceptaciones', true],
        revision_menor: ['revisión menor', 'revisiones menores', true],
        revision_mayor: ['revisión mayor', 'revisiones mayores', true],
        rechazar: ['rechazo', 'rechazos', false],
      };
  const PROVIDERS = { anthropic: 'Anthropic', openai: 'OpenAI', gemini: 'Gemini', local: 'Local' };
  const using = (s) =>
    s?.proveedor === 'local' ? s.modelo_local || 'Local' : PROVIDERS[s?.proveedor] || s?.proveedor || '';
  const shown = (full) => {
    const h = halves(full);
    return EN ? h.en || h.es : h.es;
  };

  const ICONS = {
    folder:
      '<path d="M3.5 7.5a2 2 0 0 1 2-2h3.6l2 2h7.4a2 2 0 0 1 2 2v7.5a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/>',
    upload: '<path d="M12 15.5V4.5M7.5 9 12 4.5 16.5 9M4.5 15v2.5a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V15"/>',
    pdf: '<path d="M7 3.5h6.5l4.5 4.5v10.5a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-13a2 2 0 0 1 2-2z"/><path d="M13.5 3.5V8H18"/>',
    check: '<path d="M5 12.5 9.8 17 19 7.5"/>',
    right: '<path d="m9.5 6 6 6-6 6"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    close: '<path d="M7 7l10 10M17 7 7 17"/>',
    book: '<path d="M5 4.5h10.5a3 3 0 0 1 3 3v12H8a3 3 0 0 1-3-3z"/><path d="M5 16.5a3 3 0 0 1 3-3h10.5"/>',
    stop: '<rect x="6.5" y="6.5" width="11" height="11" rx="2"/>',
    key: '<circle cx="8" cy="12" r="3.5"/><path d="M11.5 12h8.5M17 12v3M20 12v2.5"/>',
    alert:
      '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5"/><circle cx="12" cy="16.4" r=".4" fill="currentColor"/>',
    search: '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l4.5 4.5"/>',
    reveal:
      '<path d="M3.5 7.5a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/><path d="M10 15l4-4M11 11h3v3"/>',
    addfolder:
      '<path d="M3.5 7.5a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/><path d="M12 11v5M9.5 13.5h5"/>',
    doc: '<path d="M6.5 3.5h7l4 4v12a1 1 0 0 1-1 1h-10a1 1 0 0 1-1-1v-15a1 1 0 0 1 1-1z"/><path d="M13.5 3.5v4h4M9 12.5h6M9 15.5h6"/>',
    data: '<rect x="4" y="4.5" width="16" height="15" rx="2"/><path d="M4 9.5h16M4 14.5h16M10 4.5v15"/>',
    code: '<path d="M9 8l-4 4 4 4M15 8l4 4-4 4"/>',
    trash: '<path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12"/>',
    arrow: '<path d="M5 12h13M13.5 7.5 18 12l-4.5 4.5"/>',
    undo: '<path d="M8 8.5H14a5 5 0 0 1 0 10h-4"/><path d="M11 5 7.5 8.5 11 12"/>',
  };
  document.body.insertAdjacentHTML(
    'afterbegin',
    `<svg width="0" height="0" style="position:absolute" aria-hidden="true">${Object.entries(ICONS)
      .map(([k, v]) => `<symbol id="i-${k}" viewBox="0 0 24 24">${v}</symbol>`)
      .join('')}</svg>`,
  );
  const icon = (k) => `<svg class="i" aria-hidden="true"><use href="#i-${k}"/></svg>`;

  async function api(path, options = {}) {
    const res = await fetch(path, { ...options, headers: { ...(options.headers || {}), 'X-Basis': TOKEN } });
    const data = await res.json().catch(() => ({}));
    if (!res.ok)
      throw new Error(
        data.error || L(`El servidor respondió ${res.status}.`, `The server answered ${res.status}.`),
      );
    return data;
  }

  const state = { status: null, review: null };
  let stream = null;

  const announce = (text) => {
    $('#announce').textContent = text;
  };
  const entries = () => state.review?.papers || [];
  const byKey = (k) => entries().find((p) => p.key === k);
  const failed = (p) => p.data && !p.data.claims.length && p.data.errors.length;
  const live = () => !!state.review?.live;
  const PHASES = ['leer', 'buscar', 'mapear', 'comprobar', 'rebatir', 'redactar'];
  const RECOMMENDS = EN
    ? {
        aceptar: 'accepting it',
        revision_menor: 'a minor revision',
        revision_mayor: 'a major revision',
        rechazar: 'rejecting it',
      }
    : {
        aceptar: 'aceptarlo',
        revision_menor: 'una revisión menor',
        revision_mayor: 'una revisión mayor',
        rechazar: 'rechazarlo',
      };
  const minutes = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
  const alone = (n) => (n === 1 ? L('uno', 'one') : word(n));
  const papers = (n) =>
    n === 1 ? L('un artículo', 'one paper') : L(`${word(n)} artículos`, `${word(n)} papers`);

  function listNames(names) {
    if (names.length <= 2) return names.join(L(' y ', ' and '));
    return L(
      `${names.slice(0, 2).join(', ')} y ${names.length - 2} más`,
      `${names.slice(0, 2).join(', ')} and ${names.length - 2} more`,
    );
  }

  function sync(into, from) {
    const was = [...into.childNodes];
    const now = [...from.childNodes];
    now.forEach((n, i) => {
      const o = was[i];
      if (!o) return into.append(n);
      if (o.nodeType !== n.nodeType || o.nodeName !== n.nodeName) return into.replaceChild(n, o);
      if (n.nodeType === Node.TEXT_NODE) {
        if (o.nodeValue !== n.nodeValue) o.nodeValue = n.nodeValue;
        return;
      }
      if (n.nodeType !== Node.ELEMENT_NODE) return;
      for (const { name } of [...o.attributes]) if (!n.hasAttribute(name)) o.removeAttribute(name);
      for (const { name, value } of [...n.attributes])
        if (o.getAttribute(name) !== value) o.setAttribute(name, value);
      sync(o, n);
    });
    for (let i = was.length - 1; i >= now.length; i--) was[i].remove();
  }
  function morph(el, html) {
    if (!el || el.dataset.html === html) return;
    const t = document.createElement('template');
    t.innerHTML = html;
    sync(el, t.content);
    el.dataset.html = html;
  }

  function renderBar() {
    const s = state.status;
    const key = $('#key-button');
    key.hidden = !s || live();
    const ok = s?.proveedor && !s.problema;
    key.innerHTML = `${icon('key')}<span>APIs</span>${ok ? '<i class="dot" aria-hidden="true"></i>' : ''}`;
    key.setAttribute(
      'aria-label',
      ok
        ? L(
            `APIs: ahora con ${using(s)}. Cambiar de proveedor o de clave`,
            `APIs: now using ${using(s)}. Change provider or key`,
          )
        : L('APIs: poner una clave', 'APIs: add a key'),
    );
    const flip = $('#lang-button');
    flip.hidden = live() || !!sending;
    flip.setAttribute(
      'aria-label',
      L('Idioma: español. Pasar a inglés (English)', 'Language: English. Switch to Spanish (Español)'),
    );
    const add = $('#new-button');
    add.hidden = !state.review;
    add.classList.toggle('warn', live());
    add.classList.remove('armed');
    add.innerHTML = live()
      ? `${icon('stop')}<span>${L('Detener', 'Stop')}</span>`
      : `${icon('plus')}<span>${L('Nueva revisión', 'New review')}</span>`;
    add.setAttribute(
      'aria-label',
      live() ? L('Detener la revisión', 'Stop the review') : L('Nueva revisión', 'New review'),
    );
  }

  function renderCover() {
    const s = state.status || {};
    const est = s.estimacion;
    const text = s.problema
      ? L(
          '<b>Primero, tu clave de API</b> de Anthropic, OpenAI o Gemini. Se pega una vez y basis la comprueba al momento. También sirve un modelo local de Ollama.',
          '<b>First, your API key</b> for Anthropic, OpenAI or Gemini. Paste it once and basis checks it right away. A local Ollama model works too.',
        )
      : `${L('Uno o varios PDF a la vez, o <button type="button" class="link" data-pick="folder">la carpeta de un artículo</button> con sus datos.', 'One or more PDFs at once, or <button type="button" class="link" data-pick="folder">a paper’s folder</button> with its data.')}${est ? ` ${pace(s)}` : ''}`;
    const first = s.problema
      ? `<button class="btn prim" data-action="key">${icon('key')}${L('Poner mi clave', 'Add my key')}</button>`
      : `<button class="btn prim" data-action="choose">${icon('upload')}${L('Elegir PDF', 'Choose PDFs')}</button>`;
    const saved = (s.revisiones || []).length;
    $('#view').innerHTML = `<section class="cover">
      <div class="title"><h1>${L('<span class="ln">Suelta un artículo. basis marca</span> <span class="ln"><mark class="hl v-verificada" style="--d:350ms">lo que se sostiene</mark><span class="callout">1</span>, <mark class="hl v-contradicha" style="--d:800ms">lo que no</mark> y</span> <span class="ln"><mark class="hl v-no_evaluable split" style="--d:1200ms"><span class="u">lo que no</span> <span class="u">se puede saber</span></mark>.</span>', '<span class="ln">Drop a paper. basis marks</span> <span class="ln"><mark class="hl v-verificada" style="--d:350ms">what holds up</mark><span class="callout">1</span>, <mark class="hl v-contradicha" style="--d:800ms">what doesn’t</mark></span> <span class="ln">and <mark class="hl v-no_evaluable split" style="--d:1200ms"><span class="u">what can’t</span> <span class="u">be known</span></mark>.</span>')}</h1></div>
      <aside class="margin-note"><b>1</b><span>${L('Y al margen, la frase exacta del PDF que lo sostiene, con su página.', 'And in the margin, the exact sentence from the PDF that backs it, with its page.')}</span></aside>
      <div class="below"><p>${text}</p>
        <div class="actions">${first}${saved ? `<button class="btn" type="button" data-action="reviews">${icon('book')}${L('Abrir una revisión', 'Open a review')}</button>` : ''}</div></div>
    </section>`;
  }

  function pace(s) {
    const e = s.estimacion;
    const who = PROVIDERS[s.proveedor] || s.proveedor;
    return L(
      `Unos <b>${usd(e.coste)}</b> y <b>${secs(e.segundos)}</b> por artículo con ${esc(who)}.`,
      `About <b>${usd(e.coste)}</b> and <b>${secs(e.segundos)}</b> per paper with ${esc(who)}.`,
    );
  }

  function verdicts() {
    const list = entries();
    const ok = list.filter((p) => p.data && !failed(p));
    const lost = list.filter(failed).length;
    const groups = Object.keys(REC)
      .map((k) => [k, ok.filter((p) => p.data.recommendation === k).length])
      .filter(([, n]) => n)
      .sort((a, b) => b[1] - a[1]);
    const parts = groups.map(([k, n], g) => {
      const what = `<span class="r-${k}">${REC[k][0]}</span>`;
      const who =
        n > 1 && n === list.length
          ? n === 2
            ? L('los dos', 'both')
            : L(`los ${word(n)}`, `all ${word(n)}`)
          : alone(n);
      return g
        ? `${who}, ${what}`
        : `${who} ${EN ? pl(n, 'asks for', 'ask for') : pl(n, 'pide', 'piden')} ${what}`;
    });
    if (lost)
      parts.push(
        L(`${alone(lost)} no se ${pl(lost, 'pudo', 'pudieron')} leer`, `${alone(lost)} could not be read`),
      );
    return cap(
      parts.length > 1
        ? `${parts.slice(0, -1).join(', ')}${L(' y ', ' and ')}${parts.at(-1)}`
        : parts[0] || '',
    );
  }

  function lead() {
    const r = state.review;
    const list = entries();
    const open = list.filter((p) => !p.data);
    const one = list.length === 1;
    if (one && list[0].data) {
      const d = list[0].data;
      return failed(list[0])
        ? L('No se pudo leer.', 'It could not be read.')
        : `${L('Recomienda', 'Recommends')} <span class="r-${esc(d.recommendation)}">${esc(RECOMMENDS[d.recommendation])}</span>.`;
    }
    if (!open.length)
      return `${verdicts()}.${r.collecting && !r.done ? L(' Falta el resumen de la colección.', ' The collection summary is still being written.') : ''}`;
    if (list.some((p) => p.data && !failed(p)))
      return `${verdicts()}. ${open.length === 1 ? L('Queda uno.', 'One to go.') : L(`Quedan ${word(open.length)}.`, `${cap(word(open.length))} to go.`)}`;
    const lost = list.length - open.length;
    const tail = lost
      ? L(
          ` ${cap(alone(lost))} no se ${pl(lost, 'pudo', 'pudieron')} leer.`,
          ` ${cap(alone(lost))} could not be read.`,
        )
      : '';
    const phase = Math.min(...open.map((p) => p.phase));
    if (phase === 1)
      return (
        L(
          `Buscando los datos y el código que ${pl(open.length, 'cita', 'citan')}.`,
          `Fetching the data and code ${pl(open.length, 'it cites', 'they cite')}.`,
        ) + tail
      );
    if (phase === 3) {
      const n = open.reduce((s, p) => s + p.found, 0);
      return (
        (n
          ? L(
              `Comprobando ${word(n, true)} ${pl(n, 'afirmación', 'afirmaciones')} con sus páginas y sus datos.`,
              `Checking ${word(n)} ${pl(n, 'claim', 'claims')} against ${one ? 'its' : 'their'} pages and data.`,
            )
          : L('Comprobando sus afirmaciones.', 'Checking its claims.')) + tail
      );
    }
    if (phase === 4)
      return L('Intentando rebatir lo que ha encontrado.', 'Trying to rebut what it found.') + tail;
    if (phase === 5)
      return (
        L(
          `Redactando ${pl(open.length, 'la recomendación', 'las recomendaciones')}.`,
          `Writing the ${pl(open.length, 'recommendation', 'recommendations')}.`,
        ) + tail
      );
    if (open.length > 1)
      return L(`Leyendo ${papers(open.length)} a la vez.`, `Reading ${papers(open.length)} at once.`) + tail;
    if (phase === 2) return L('Leyendo el artículo.', 'Reading the paper.') + tail;
    return (
      (one
        ? L('Leyendo la carpeta.', 'Reading the folder.')
        : L(`Leyendo ${papers(1)}.`, `Reading ${papers(1)}.`)) + tail
    );
  }

  function marks(p, big) {
    let inner;
    if (p.data) inner = (p.marks || []).map(markOf).join('');
    else if (!p.found) inner = '<i class="ghost"></i><i class="ghost"></i><i class="ghost"></i>';
    else
      inner = Array.from(
        { length: p.found },
        (_, k) => `<i class="${k < p.checked ? 'done' : 'found'}"></i>`,
      ).join('');
    return `<span class="fp${big ? ' big' : ''}" aria-hidden="true"><span>${inner}</span></span>`;
  }

  function rollItem(p) {
    const one = entries().length === 1;
    const name = one && p.title ? p.title : p.name;
    const cls = [
      p.phase >= 0 || p.data ? 'on' : '',
      p.data ? (failed(p) ? 'lost' : `end r-${esc(p.data.recommendation)}`) : '',
    ]
      .filter(Boolean)
      .join(' ');
    if (failed(p))
      return `<li class="${cls}"><b>${esc(name)}</b><small>${esc(p.data.errors[0])}</small></li>`;
    const said = p.data
      ? `${shown(p.data.recommendation_label)}`
      : p.found
        ? L(
            `${p.checked} de ${p.found} ${pl(p.found, 'afirmación comprobada', 'afirmaciones comprobadas')}`,
            `${p.checked} of ${p.found} ${pl(p.found, 'claim', 'claims')} checked`,
          )
        : L('leyendo', 'reading');
    return `<li class="${cls}"><b>${esc(name)}</b>${marks(p, one)}<span class="sr">: ${esc(said)}</span></li>`;
  }

  function meta() {
    const r = state.review;
    const t = Math.max(0, (r.ended ?? now()) - r.began);
    const parts = [`<span><b>${minutes(t)}</b></span>`];
    const estimate = r.live ? r.estimate : null;
    if (r.cost > 0 || estimate)
      parts.push(
        `<span><b>${usd(r.cost || 0)}</b>${estimate ? L(` de ≈ ${usd(estimate.coste)}`, ` of ≈ ${usd(estimate.coste)}`) : ''}</span>`,
      );
    const left = estimate ? estimate.segundos - t : 0;
    if (left > 2) {
      const span = left < 60 ? `${Math.ceil(left / 5) * 5} s` : `${Math.round(left / 60)} min`;
      parts.push(`<span>${L(`faltan ≈ ${span}`, `≈ ${span} left`)}</span>`);
    }
    return parts.join('');
  }

  function notices() {
    const r = state.review;
    const out = (r.notes || []).map((n) => `<p class="notice">${icon('alert')}<span>${esc(n)}</span></p>`);
    if (r.error) out.unshift(`<p class="notice bad">${icon('alert')}<span>${esc(r.error)}</span></p>`);
    return out.join('');
  }

  function renderLive() {
    const r = state.review;
    $('#view').innerHTML = `<section class="frase live">${notices()}
      <h1 class="lead"></h1>
      <ul class="roll" aria-label="${L('Artículos', 'Papers')}"></ul>
      <p class="meta tab"></p>
      <a class="btn prim go" href="${screen(r.id)}" hidden>${L('Abrir la revisión', 'Open the review')}${icon('arrow')}</a>
    </section>`;
    paintLive();
  }

  function paintLive() {
    const box = $('.frase.live');
    if (!box) return;
    const h = $('.lead', box);
    const text = lead();
    if (h.dataset.text !== text) {
      h.dataset.text = text;
      h.innerHTML = text;
      if (!still) {
        h.classList.remove('swap');
        void h.offsetWidth;
        h.classList.add('swap');
      }
      announce(h.textContent);
    }
    morph($('.roll', box), entries().map(rollItem).join(''));
    $('.go', box).hidden = !state.review.done;
    tick();
  }

  function tick() {
    const box = $('.frase.live .meta');
    if (state.review && box) morph(box, meta());
  }
  setInterval(() => {
    if (live()) tick();
  }, 250);

  function render() {
    renderBar();
    const view = state.review ? 'live' : pending.length ? 'ready' : 'cover';
    document.body.dataset.view = view;
    if (view !== 'ready') {
      listed = 0;
      shownLead = '';
    }
    if (view === 'cover') renderCover();
    else if (view === 'ready') renderReady();
    else renderLive();
  }

  function onEvent(id, ev) {
    const r = state.review;
    if (ev.tipo === 'inicio') {
      state.review = {
        id,
        live: true,
        done: false,
        notes: ev.avisos || [],
        error: null,
        collecting: false,
        began: ev.inicio,
        ended: null,
        cost: 0,
        estimate: null,
        papers: ev.articulos.map((a) => ({
          key: a.clave,
          name: a.nombre,
          title: '',
          phase: -1,
          found: 0,
          checked: 0,
          data: null,
          marks: null,
        })),
      };
      return document.body.dataset.view === 'ready' ? transition(render) : render();
    }
    if (!r || r.id !== id) return;
    const p = ev.clave ? byKey(ev.clave) : null;
    if (ev.tipo === 'etapa') {
      if (!p || p.data) return;
      p.phase = Math.max(p.phase, PHASES.indexOf(ev.fase));
    } else if (ev.tipo === 'titulo') {
      if (!p) return;
      p.title = ev.titulo;
      p.name = ev.nombre;
    } else if (ev.tipo === 'afirmaciones') {
      if (!p || p.data) return;
      p.found = ev.encontradas;
      p.checked = ev.comprobadas;
    } else if (ev.tipo === 'estimacion') {
      r.estimate = { coste: ev.coste, segundos: ev.segundos };
    } else if (ev.tipo === 'coste') {
      r.cost = ev.total;
      return tick();
    } else if (ev.tipo === 'articulo') {
      const q = byKey(ev.datos.key);
      if (!q) return;
      Object.assign(q, { data: ev.datos, marks: ev.marcas, title: ev.datos.title || q.title });
    } else if (ev.tipo === 'coleccion') {
      r.collecting = true;
    } else if (ev.tipo === 'fin') {
      closeStream();
      Object.assign(r, { live: false, done: true, ended: ev.t });
      renderBar();
      paintLive();
      return $('.frase.live .go')?.focus({ preventScroll: true, focusVisible: false });
    } else if (ev.tipo === 'detenida') {
      closeStream();
      state.review = null;
      announce(L('Revisión detenida.', 'Review stopped.'));
      return refreshStatus().then(render);
    } else if (ev.tipo === 'error') {
      closeStream();
      Object.assign(r, { live: false, error: ev.mensaje, ended: ev.t });
      return render();
    }
    paintLive();
  }

  function closeStream() {
    stream?.close();
    stream = null;
  }

  function follow(id) {
    closeStream();
    stream = new EventSource(`/api/revisiones/${encodeURIComponent(id)}/eventos`);
    stream.onmessage = (e) => onEvent(id, JSON.parse(e.data));
    stream.onerror = () => {
      if (stream?.readyState === EventSource.CLOSED) {
        closeStream();
        refreshStatus().then(() => {
          if (state.review?.live) {
            state.review.live = false;
            state.review.error = L(
              'Se perdió la conexión con basis. Vuelve a abrirlo desde la terminal.',
              'The connection to basis was lost. Open it again from the terminal.',
            );
          }
          render();
        });
      }
    };
  }

  async function refreshStatus() {
    try {
      state.status = await api('/api/estado');
    } catch {
      /* keep the last known status */
    }
  }

  const screen = (id) => `/revision/${encodeURIComponent(id)}`;
  function openSaved(id) {
    if (!live()) location.assign(screen(id));
  }

  const menu = $('#add-menu');
  menu.innerHTML = `<button type="button" data-pick="files">${icon('pdf')}${L('Archivos', 'Files')}</button><button type="button" data-pick="folder">${icon('addfolder')}${L('Una carpeta', 'A folder')}</button>`;
  let pending = [];
  let sending = null;
  let problem = '';
  let listed = 0;
  let shownLead = '';
  if (!('closedBy' in HTMLDialogElement.prototype)) {
    for (const d of [$('#key'), $('#reviews')]) {
      d.addEventListener('click', (e) => {
        if (e.target !== d) return;
        const b = d.getBoundingClientRect();
        if (b.top <= e.clientY && e.clientY <= b.bottom && b.left <= e.clientX && e.clientX <= b.right)
          return;
        d.close();
      });
    }
  }

  const GENERIC =
    /^(?:supp|suppl|supplements?|supplementary|si|esm|appendix|appendices|extended|additional|online|fig|figs|figures?|tables?|data|datasets?|code|scripts|src|source|materials?|information|info|files|raw|processed|results|outputs?|docs?|documentation|images|img|media|assets|analysis|notebooks|methods|and|[0-9]+)$/;
  const generic = (name) =>
    name
      .toLowerCase()
      .split(/[^a-z0-9]+/)
      .filter(Boolean)
      .every((w) => GENERIC.test(w));
  const stem = (name) => name.replace(/\.[^.]*$/, '');
  const paperText = (name) =>
    /\.(md|txt|rst)$/i.test(name) &&
    /paper|article|manuscript|main|preprint/i.test(stem(name)) &&
    !/correct|errat|corrigend|retract|addend|amend|expression.of.concern/i.test(stem(name));

  // Mirrors runner.discover: papers at the top, else one per named subfolder, else the folder itself.
  function papersInside(x) {
    const rel = x.files.map((f) => f.path.split('/').slice(1)).filter((parts) => parts.length);
    const top = rel.filter((parts) => parts.length === 1).map((parts) => parts[0]);
    if (top.some((n) => DOCUMENT.test(n))) return 1;
    const holding = new Set(
      rel.filter((parts) => parts.length > 1 && DOCUMENT.test(parts.at(-1))).map((parts) => parts[0]),
    );
    const named = [...holding].filter((d) => !generic(d)).length;
    return named || (holding.size || top.some(paperText) ? 1 : 0);
  }

  function extras(paths) {
    const count = (re) => paths.filter((path) => re.test(path)).length;
    const data = count(DATA),
      code = count(CODE),
      supp = Math.max(0, count(MAIN) - 1);
    const parts = [
      data && L(`${data} de datos`, `${data} data ${pl(data, 'file', 'files')}`),
      code && L(`${code} de código`, `${code} code ${pl(code, 'file', 'files')}`),
      supp &&
        L(
          `${supp} ${pl(supp, 'suplemento', 'suplementos')}`,
          `${supp} ${pl(supp, 'supplement', 'supplements')}`,
        ),
    ].filter(Boolean);
    if (!parts.length) return '';
    return (
      L('con ', 'with ') +
      (parts.length > 1 ? `${parts.slice(0, -1).join(', ')}${L(' y ', ' and ')}${parts.at(-1)}` : parts[0])
    );
  }

  // Mirrors server.arrange: one loose paper takes everything else as its material.
  function plan() {
    const loose = pending.filter((x) => x.kind === 'file' && DOCUMENT.test(x.name));
    const owner = loose.length === 1 ? loose[0] : null;
    const rows = pending.map((x) => {
      if (x.kind === 'file' && DOCUMENT.test(x.name)) return { n: 1, ok: true, note: '' };
      if (owner) return { n: 0, ok: true, note: L(`va con ${owner.name}`, `goes with ${owner.name}`) };
      if (x.kind === 'file')
        return {
          n: 0,
          ok: false,
          note: loose.length
            ? L('no se sabe de qué artículo es', 'no telling which paper it belongs to')
            : L('no es un artículo', 'not a paper'),
        };
      const n = papersInside(x);
      if (!n) return { n, ok: false, note: L('no hay ningún artículo dentro', 'no paper inside') };
      return { n, ok: true, note: n > 1 ? papers(n) : extras(x.files.map((f) => f.path)) };
    });
    const n = rows.reduce((a, r) => a + r.n, 0);
    const used = pending.filter((x, i) => rows[i].ok).flatMap((x) => x.files.map((f) => f.path));
    return { rows, n, withData: n === 1 && used.some((path) => DATA.test(path) || CODE.test(path)) };
  }

  function readyLead({ n, withData }, draw) {
    const s = state.status || {};
    if (!n) return L('Aquí no hay ningún artículo.', 'There is no paper here.');
    const count = n === 1 ? L('Un artículo', 'One paper') : cap(papers(n));
    if (s.problema)
      return `${count}. ${L(`Falta tu clave de API para ${pl(n, 'revisarlo', 'revisarlos')}.`, `basis needs your API key to review ${pl(n, 'it', 'them')}.`)}`;
    const what =
      n === 1
        ? withData
          ? L('Un artículo con sus datos', 'One paper with its data')
          : count
        : L(`${count} a la vez`, `${count} at once`);
    const est = s.estimacion;
    if (!est) return `${what}.`;
    const hl = (x, d) => `<mark class="hl${draw}" style="--d:${d}ms">${x}</mark>`;
    const t = est.segundos * Math.ceil(n / Math.max(1, est.paralelo || 1)) + (n > 1 ? est.coleccion || 0 : 0);
    const who = esc(PROVIDERS[s.proveedor] || s.proveedor);
    return L(
      `${what}: ${hl(`unos ${usd(est.coste * n)}`, 250)} y ${hl(secs(t), 450)} con ${who}.`,
      `${what}: ${hl(`about ${usd(est.coste * n)}`, 250)} and ${hl(secs(t), 450)} with ${who}.`,
    );
  }

  const uploading = () =>
    L(
      `Subiendo ${size(sending.sent)} de ${size(sending.total)}`,
      `Uploading ${size(sending.sent)} of ${size(sending.total)}`,
    );

  function readyActions(n) {
    const drop = `<button class="btn quiet" type="button" data-action="discard">${L('Descartar', 'Discard')}</button>`;
    if (sending)
      return `<button class="btn prim" type="button" disabled style="--p:${(sending.sent / sending.total).toFixed(3)}">${uploading()}</button>`;
    if (!n) return drop;
    if (state.status?.problema)
      return `<button class="btn prim" type="button" data-action="key">${icon('key')}${L('Poner mi clave', 'Add my key')}</button>${drop}`;
    return `<button class="btn prim" type="button" data-action="send">${L('Revisar', 'Review')}${icon('arrow')}</button>${drop}`;
  }

  function readyItem(x, row, i) {
    const fresh = i >= listed;
    return `<li class="on${row.ok ? '' : ' off'}${fresh ? ' new' : ''}"${fresh ? ` style="--k:${i - listed}"` : ''}><b>${esc(x.name).replace(/([_.-])/g, '$1<wbr>')}</b><button type="button" class="round x" data-remove="${i}" aria-label="${esc(L(`Quitar ${x.name}`, `Remove ${x.name}`))}">${icon('close')}</button>${row.note ? `<small>${esc(row.note)}</small>` : ''}</li>`;
  }

  function renderReady() {
    const p = plan();
    const plain = readyLead(p, '');
    const changed = plain !== shownLead;
    shownLead = plain;
    $('#view').innerHTML =
      `<section class="frase ready${sending ? ' sending' : ''}">${problem ? `<p class="notice bad">${icon('alert')}<span>${esc(problem)}</span></p>` : ''}
      <h1 class="lead${changed && !still ? ' swap' : ''}">${changed ? readyLead(p, ' draw') : plain}</h1>
      <ul class="roll" aria-label="${L('Lo que has puesto', 'What you added')}">${pending.map((x, i) => readyItem(x, p.rows[i], i)).join('')}<li class="more"><button type="button" class="btn quiet" data-action="add" aria-haspopup="true" aria-expanded="false">${icon('plus')}${L('Añadir', 'Add')}</button></li></ul>
      ${p.n ? '' : `<p class="missing">${L('basis necesita un PDF, Word, LaTeX o HTML, suelto o dentro de una carpeta.', 'basis needs a PDF, Word, LaTeX or HTML file, on its own or inside a folder.')}</p>`}
      <div class="actions">${readyActions(p.n)}</div>
    </section>`;
    listed = pending.length;
    if (changed) announce($('.ready .lead').textContent);
  }

  const focusReady = () => $('.ready .actions .btn')?.focus({ preventScroll: true, focusVisible: false });

  function wait(items) {
    if (!items.length || live() || sending) return;
    const entering = !pending.length || !!state.review;
    if (state.review) {
      closeStream();
      state.review = null;
    }
    pending = pending.concat(items);
    problem = '';
    if (!entering) return renderReady();
    transition(() => {
      render();
      scrollTo(0, 0);
      focusReady();
    });
  }

  function remove(i) {
    if (sending) return;
    pending.splice(i, 1);
    if (!pending.length) return discard();
    renderReady();
    (
      $(`.ready .x[data-remove="${Math.min(i, pending.length - 1)}"]`) || $('.ready [data-action="add"]')
    )?.focus();
  }

  function discard() {
    if (sending) return;
    pending = [];
    problem = '';
    transition(() => {
      render();
      $('[data-action="choose"]')?.focus({ preventScroll: true, focusVisible: false });
    });
  }

  function home() {
    if (live() || sending) return;
    transition(() => {
      state.review = null;
      render();
      scrollTo(0, 0);
    });
  }

  function openMenu(anchor) {
    if (menu.matches(':popover-open')) return menu.hidePopover();
    menu.showPopover();
    const a = anchor.getBoundingClientRect();
    const m = menu.getBoundingClientRect();
    const up = a.bottom + m.height + 8 > innerHeight;
    menu.style.top = `${up ? a.top - m.height - 6 : a.bottom + 6}px`;
    menu.style.left = `${Math.min(Math.max(8, a.left), innerWidth - m.width - 8)}px`;
    $('button', menu).focus();
  }
  menu.addEventListener('toggle', (e) =>
    $('.ready [data-action="add"]')?.setAttribute('aria-expanded', String(e.newState === 'open')),
  );
  menu.addEventListener('click', (e) => {
    const b = e.target.closest('[data-pick]');
    if (!b) return;
    menu.hidePopover();
    pick(b.dataset.pick, wait);
  });

  const fileItem = (file) => ({
    kind: 'file',
    name: file.name,
    size: file.size,
    files: [{ file, path: file.name }],
  });

  function folderItems(files) {
    const groups = new Map();
    for (const file of files) {
      const path = file.webkitRelativePath || file.name;
      if (path.split('/').some((part) => SKIPPED.test(part))) continue;
      const top = path.split('/')[0];
      if (!groups.has(top)) groups.set(top, { kind: 'folder', name: top, size: 0, files: [] });
      const g = groups.get(top);
      g.files.push({ file, path });
      g.size += file.size;
    }
    return [...groups.values()];
  }

  function readEntry(entry, prefix = '') {
    if (SKIPPED.test(entry.name)) return Promise.resolve([]);
    if (entry.isFile)
      return new Promise((resolve) =>
        entry.file(
          (file) => resolve([{ file, path: prefix + entry.name }]),
          () => resolve([]),
        ),
      );
    const reader = entry.createReader();
    const all = [];
    return new Promise((resolve) => {
      const more = () =>
        reader.readEntries(
          async (batch) => {
            if (!batch.length) {
              const nested = await Promise.all(all.map((e) => readEntry(e, `${prefix}${entry.name}/`)));
              resolve(nested.flat());
              return;
            }
            all.push(...batch);
            more();
          },
          () => resolve([]),
        );
      more();
    });
  }

  async function dropped(transfer) {
    const roots = [...(transfer.items || [])]
      .map((it) => (it.kind === 'file' && it.webkitGetAsEntry ? it.webkitGetAsEntry() : null))
      .filter(Boolean);
    if (!roots.length) return [...transfer.files].filter((f) => !SKIPPED.test(f.name)).map(fileItem);
    const items = [];
    for (const root of roots) {
      if (SKIPPED.test(root.name)) continue;
      const files = await readEntry(root);
      if (root.isFile) {
        if (files[0]) items.push(fileItem(files[0].file));
        continue;
      }
      if (files.length)
        items.push({
          kind: 'folder',
          name: root.name,
          size: files.reduce((a, f) => a + f.file.size, 0),
          files,
        });
    }
    return items;
  }

  function pick(kind, then) {
    const input = Object.assign(document.createElement('input'), { type: 'file', multiple: true });
    if (kind === 'folder') input.webkitdirectory = true;
    else input.accept = 'application/pdf,.pdf,.docx,.tex,.html,.htm,.nxml,.zip';
    input.addEventListener('change', () =>
      then(kind === 'folder' ? folderItems([...input.files]) : [...input.files].map(fileItem)),
    );
    input.click();
  }

  async function send() {
    if (sending || !plan().n) return;
    const files = pending.flatMap((x) => x.files);
    sending = { sent: 0, total: files.reduce((a, f) => a + f.file.size, 0) || 1 };
    problem = '';
    renderBar();
    renderReady();
    try {
      const { id } = await api('/api/revisiones', { method: 'POST' });
      for (const f of files) {
        await api(`/api/revisiones/${encodeURIComponent(id)}/archivos?ruta=${encodeURIComponent(f.path)}`, {
          method: 'PUT',
          body: f.file,
        });
        sending.sent += f.file.size;
        const b = $('.ready .actions .prim');
        if (b) {
          b.style.setProperty('--p', (sending.sent / sending.total).toFixed(3));
          b.textContent = uploading();
        }
      }
      await api(`/api/revisiones/${encodeURIComponent(id)}/iniciar`, { method: 'POST' });
      pending = [];
      sending = null;
      follow(id);
    } catch (error) {
      sending = null;
      problem = error.message;
      renderBar();
      renderReady();
    }
  }

  async function stop(button) {
    if (!button.classList.contains('armed')) {
      button.classList.add('armed');
      button.innerHTML = `${icon('stop')}<span>${L('¿Detener? Se pierde lo hecho', 'Stop? The work so far is lost')}</span>`;
      setTimeout(() => {
        if (live()) renderBar();
      }, 4000);
      return;
    }
    try {
      await api(`/api/revisiones/${encodeURIComponent(state.review.id)}/detener`, { method: 'POST' });
    } catch (error) {
      announce(error.message);
    }
  }

  const keyBox = $('#key');
  const GUESS = [
    ['sk-ant-', 'anthropic'],
    ['AIza', 'gemini'],
    ['sk-', 'openai'],
  ];
  const ROOM = 65536;
  const SHOWN_MODELS = 2;
  const sheet = { pick: 'anthropic', editing: false, problem: '', model: '' };
  let localModels = null;

  const inUse = (k) => state.status?.proveedor === k && !state.status?.problema;
  const keyed = (k) => inUse(k) || (state.status?.disponibles || []).includes(k);
  const modelLine = (m) =>
    `${num(m.bytes / 1e9, 1)} GB${m.contexto ? ` · ${num(m.contexto)} tokens` : ''}${m.imagenes ? L(' · lee imágenes', ' · reads images') : ''}`;

  function railState(k) {
    if (inUse(k)) return L('En uso', 'In use');
    if (k !== 'local') return keyed(k) ? L('Clave guardada', 'Key saved') : L('Sin clave', 'No key');
    if (!localModels) return 'Ollama';
    if (localModels.problema) return L('Sin Ollama', 'No Ollama');
    const n = localModels.modelos.length;
    return n
      ? L(`${n} ${pl(n, 'modelo', 'modelos')} en Ollama`, `${n} ${pl(n, 'model', 'models')} in Ollama`)
      : L('Sin modelos', 'No models');
  }

  function modelOrder() {
    const all = [...(localModels?.modelos || [])].sort((a, b) => b.bytes - a.bytes);
    const at = all.findIndex((m) => m.nombre === sheet.model);
    if (at > 0) all.unshift(...all.splice(at, 1));
    return all;
  }

  function localHint() {
    if (!localModels) return L('Buscando Ollama en este equipo…', 'Looking for Ollama on this computer…');
    if (localModels.problema) return esc(localModels.problema);
    if (!localModels.modelos.length)
      return L(
        'Ollama no tiene modelos de texto. Descarga uno, por ejemplo con <code>ollama pull qwen3:14b</code>.',
        'Ollama has no text models. Download one, for example with <code>ollama pull qwen3:14b</code>.',
      );
    const m = localModels.modelos.find((x) => x.nombre === sheet.model);
    const room =
      m && m.contexto < ROOM
        ? L(
            ` Este admite ${num(m.contexto)} tokens: los artículos largos quizá no quepan.`,
            ` This one takes ${num(m.contexto)} tokens: long papers may not fit.`,
          )
        : '';
    return (
      L(
        'Gratis y sin conexión, pero más lento y menos fiable que los modelos de pago: revisa cada hallazgo antes de darlo por bueno.',
        'Free and offline, but slower and less reliable than paid models: check every finding before trusting it.',
      ) + room
    );
  }

  const remember = (local) =>
    `<label class="remember"><input type="checkbox" name="recordar" checked><span>${local ? L('Recordarlo en este equipo, en el archivo <code>.env</code> de basis', 'Remember it on this computer, in basis’s <code>.env</code> file') : L('Recordarla en este equipo, en el archivo <code>.env</code> de basis', 'Remember it on this computer, in basis’s <code>.env</code> file')}</span></label>`;
  const problemBox = () =>
    `<div class="problem">${sheet.problem ? `<p class="notice bad">${icon('alert')}<span>${esc(sheet.problem)}</span></p>` : ''}</div>`;
  const modelRow = (m) =>
    `<label><input type="radio" name="modelo" value="${esc(m.nombre)}"${m.nombre === sheet.model ? ' checked' : ''}><span><b>${esc(m.nombre)}</b><small>${modelLine(m)}</small></span></label>`;

  function localDetail(title) {
    const s = state.status || {};
    const say = inUse('local')
      ? `<p class="say">${L('En uso', 'In use')}: <b>${esc(s.modelo_local)}</b>.</p>`
      : '';
    const models = modelOrder();
    if (!models.length) return `${title}${say}<p class="hint">${localHint()}</p>${problemBox()}`;
    const extra = models.length - SHOWN_MODELS;
    const more =
      extra > 0
        ? `<button type="button" class="more" popovertarget="all-models">${icon('plus')}<span>${L(`${extra} ${pl(extra, 'modelo más', 'modelos más')}`, `${extra} more ${pl(extra, 'model', 'models')}`)}</span></button>`
        : '';
    const all =
      extra > 0
        ? `<div popover id="all-models" aria-label="${L('Modelos de Ollama', 'Ollama models')}"><p>${L(`${models.length} modelos en Ollama`, `${models.length} models in Ollama`)}</p><ul>${models.map((m) => `<li><button type="button" data-model="${esc(m.nombre)}" aria-pressed="${m.nombre === sheet.model}"><span><b>${esc(m.nombre)}</b><small>${modelLine(m)}</small></span>${m.nombre === sheet.model ? icon('check') : ''}</button></li>`).join('')}</ul></div>`
        : '';
    return `${title}${say}<form class="modelform" data-form="local">
        <fieldset class="models"><legend class="sr">${L('Modelo de Ollama', 'Ollama model')}</legend>${models.slice(0, SHOWN_MODELS).map(modelRow).join('')}${more}</fieldset>
        <p class="hint">${localHint()}</p>
        ${remember(true)}
        ${problemBox()}
        <button class="btn prim" type="submit">${L('Usar este modelo', 'Use this model')}</button>
      </form>${all}`;
  }

  function detail() {
    const k = sheet.pick;
    const name = PROVIDERS[k];
    const title = `<h3>${inUse(k) ? `<span class="hl v-verificada">${name}</span>` : name}</h3>`;
    if (k === 'local') return localDetail(title);
    if (keyed(k) && !sheet.editing) {
      return `${title}<p class="say">${inUse(k) ? L('En uso, con la clave guardada.', 'In use, with the saved key.') : L('Clave guardada.', 'Key saved.')}</p>
        ${problemBox()}
        <div class="acts">${inUse(k) ? '' : `<button class="btn prim" type="button" data-use="${k}">${icon('check')}${L(`Usar ${name}`, `Use ${name}`)}</button>`}<button class="link" type="button" data-edit>${L('Cambiar la clave', 'Change the key')}</button></div>`;
    }
    return `${title}${keyed(k) ? `<p class="say">${L('La nueva clave reemplaza a la guardada.', 'The new key replaces the saved one.')}</p>` : ''}
      <form class="keyform" data-form="key">
        <label class="field"><span class="sr">${L(`Clave de ${name}`, `${name} key`)}</span><input type="password" name="clave" autocomplete="off" spellcheck="false" autocapitalize="off" placeholder="${L('Pega la clave aquí', 'Paste the key here')}" required></label>
        ${k === 'gemini' ? `<p class="hint">${L('Gemini necesita una clave con facturación activada: con la gratuita no alcanza para revisar un artículo.', 'Gemini needs a key with billing enabled: the free tier is not enough to review a paper.')}</p>` : ''}
        ${remember(false)}
        ${problemBox()}
        <div class="acts"><button class="btn prim" type="submit">${L('Comprobar y usar', 'Check and use')}</button>${keyed(k) ? `<button class="link" type="button" data-keep>${L('Mantener la guardada', 'Keep the saved one')}</button>` : ''}</div>
      </form>`;
  }

  function paintRail() {
    for (const b of $$('[data-pick]', keyBox)) {
      const k = b.dataset.pick;
      b.setAttribute('aria-current', String(sheet.pick === k));
      b.innerHTML = `<b>${PROVIDERS[k]}${inUse(k) ? '<i class="dot" aria-hidden="true"></i>' : ''}</b><small>${railState(k)}</small>`;
    }
  }
  function paintDetail() {
    paintRail();
    $('.detail', keyBox).innerHTML = detail();
  }
  function paintKey() {
    const s = state.status || {};
    const foot = s.proveedor && !s.problema && s.estimacion ? `<footer>${pace(s)}</footer>` : '';
    keyBox.innerHTML = `<div class="sheet">
      <header><div><h2 id="key-title">APIs</h2><p>${L('basis le pide cada revisión a un modelo. Las claves se quedan en este equipo y solo viajan a su proveedor.', 'basis asks a model for each review. Keys stay on this computer and only travel to their provider.')}</p></div><button type="button" class="round" data-close aria-label="${L('Cerrar', 'Close')}">${icon('close')}</button></header>
      <div class="panes"><nav class="rail" aria-label="${L('Proveedores', 'Providers')}">${Object.keys(
        PROVIDERS,
      )
        .map((k) => `<button type="button" data-pick="${k}"></button>`)
        .join('')}</nav><section class="detail"></section></div>
      ${foot}
    </div>`;
    paintDetail();
  }

  async function loadModels() {
    if (loadModels.running) return;
    loadModels.running = true;
    try {
      localModels = await api('/api/local');
    } catch (error) {
      localModels = { modelos: [], problema: error.message };
    }
    loadModels.running = false;
    const models = localModels.modelos;
    if (!models.some((m) => m.nombre === sheet.model))
      sheet.model = models.reduce((big, m) => (m.bytes > big.bytes ? m : big), models[0] ?? {}).nombre || '';
    if (!keyBox.open) return;
    if (sheet.pick === 'local') paintDetail();
    else paintRail();
  }

  async function settle(path, payload, message) {
    const done = await api(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    keyBox.close();
    await refreshStatus();
    render();
    announce(message(done));
  }
  function showProblem(error) {
    sheet.problem = error.message;
    const box = $('.detail .problem', keyBox);
    if (box) box.outerHTML = problemBox();
  }

  function openKey() {
    if (live()) return;
    const s = state.status || {};
    sheet.pick = s.proveedor && !s.problema ? s.proveedor : s.disponibles?.[0] || 'anthropic';
    sheet.editing = false;
    sheet.problem = '';
    sheet.model = s.modelo_local || sheet.model;
    paintKey();
    if (!keyBox.open) keyBox.showModal();
    loadModels();
    (sheet.pick === 'local' || keyed(sheet.pick)
      ? $(`[data-pick="${sheet.pick}"]`, keyBox)
      : $('input[name="clave"]', keyBox)
    )?.focus();
  }

  keyBox.addEventListener('click', async (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.hasAttribute('data-close')) return keyBox.close();
    if (b.dataset.pick) {
      sheet.pick = b.dataset.pick;
      sheet.editing = false;
      sheet.problem = '';
      paintDetail();
      return;
    }
    if (b.hasAttribute('data-edit') || b.hasAttribute('data-keep')) {
      sheet.editing = b.hasAttribute('data-edit');
      sheet.problem = '';
      paintDetail();
      ($('input[name="clave"]', keyBox) || $(`[data-pick="${sheet.pick}"]`, keyBox)).focus();
      return;
    }
    if (b.dataset.model) {
      sheet.model = b.dataset.model;
      $('#all-models', keyBox)?.hidePopover();
      paintDetail();
      $('input[name="modelo"]:checked', keyBox)?.focus();
      return;
    }
    if (b.dataset.use) {
      b.disabled = true;
      sheet.problem = '';
      try {
        await settle('/api/proveedor', { proveedor: b.dataset.use }, () =>
          L(`Ahora se usa ${using(state.status)}.`, `Now using ${using(state.status)}.`),
        );
      } catch (error) {
        b.disabled = false;
        showProblem(error);
      }
    }
  });
  keyBox.addEventListener('change', (e) => {
    if (e.target.name !== 'modelo') return;
    sheet.model = e.target.value;
    $('.modelform .hint', keyBox).innerHTML = localHint();
  });
  keyBox.addEventListener('input', (e) => {
    if (e.target.name !== 'clave') return;
    const hit = GUESS.find(([prefix]) => e.target.value.trim().startsWith(prefix));
    if (!hit || hit[1] === sheet.pick) return;
    const value = e.target.value;
    const keep = e.target.form.elements.namedItem('recordar').checked;
    sheet.pick = hit[1];
    sheet.editing = true;
    sheet.problem = '';
    paintDetail();
    const input = $('input[name="clave"]', keyBox);
    input.value = value;
    input.form.elements.namedItem('recordar').checked = keep;
    input.focus();
  });
  keyBox.addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    const local = form.dataset.form === 'local';
    const go = $('button[type="submit"]', form);
    const recordar = form.elements.namedItem('recordar').checked;
    go.disabled = true;
    go.textContent = local ? L('Preparando…', 'Getting ready…') : L('Comprobando…', 'Checking…');
    showProblem({ message: '' });
    try {
      if (local) {
        const modelo = $('input[name="modelo"]:checked', form)?.value || sheet.model;
        await settle('/api/local', { modelo, recordar }, (done) =>
          L(
            `Modelo local ${done.modelo} listo${done.recordada ? ' y guardado' : ''}.`,
            `Local model ${done.modelo} ready${done.recordada ? ' and saved' : ''}.`,
          ),
        );
      } else {
        const clave = form.elements.namedItem('clave').value;
        await settle('/api/clave', { clave, proveedor: sheet.pick, recordar }, (done) =>
          L(
            `Clave de ${PROVIDERS[done.proveedor] || done.proveedor} comprobada${done.recordada ? ' y guardada' : ''}.`,
            `${PROVIDERS[done.proveedor] || done.proveedor} key checked${done.recordada ? ' and saved' : ''}.`,
          ),
        );
      }
    } catch (error) {
      go.disabled = false;
      go.textContent = local
        ? L('Usar este modelo', 'Use this model')
        : L('Comprobar y usar', 'Check and use');
      showProblem(error);
    }
  });
  keyBox.addEventListener('close', () => {
    for (const input of $$('input[name="clave"]', keyBox)) input.value = '';
  });

  $('#lang-button').addEventListener('click', (e) => {
    const next = EN ? 'es' : 'en';
    basisSetLang(next);
    e.currentTarget.dataset.to = next;
    const kept =
      pending.length && !sending
        ? Promise.race([vault(pending), new Promise((r) => setTimeout(r, 4000))])
        : null;
    setTimeout(
      async () => {
        await kept;
        location.replace(location.pathname + location.search);
      },
      still ? 0 : 280,
    );
  });

  // Files waiting for review survive the reload that switches the language.
  function vault(items) {
    return new Promise((resolve) => {
      try {
        const open = indexedDB.open('basis', 1);
        open.onupgradeneeded = () => open.result.createObjectStore('waiting');
        open.onerror = () => resolve(null);
        open.onsuccess = () => {
          const db = open.result;
          try {
            const tx = db.transaction('waiting', 'readwrite');
            const store = tx.objectStore('waiting');
            const got = items ? store.put(items, 'pending') : store.get('pending');
            if (!items) store.delete('pending');
            tx.oncomplete = () => {
              db.close();
              resolve(items ? true : got.result || null);
            };
            tx.onerror = tx.onabort = () => {
              db.close();
              resolve(null);
            };
          } catch {
            db.close();
            resolve(null);
          }
        };
      } catch {
        resolve(null);
      }
    });
  }

  const shelfBox = $('#reviews');
  const toast = $('#toast');
  const shelf = { data: null, open: new Set() };
  const fold = (s) =>
    String(s ?? '')
      .normalize('NFD')
      .replace(/\p{M}/gu, '')
      .toLowerCase();
  const terms = (q) => fold(q).split(/\s+/).filter(Boolean);
  const dateFormat = (o) => new Intl.DateTimeFormat(basisLocale, o);
  const midnight = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const daysAgo = (d) => Math.round((midnight(new Date()) - midnight(d)) / 864e5);
  const thisYear = (d) => d.getFullYear() === new Date().getFullYear();
  const REC_ONE = {
    aceptar: L('Aceptar', 'Accept'),
    revision_menor: L('Revisión menor', 'Minor revision'),
    revision_mayor: L('Revisión mayor', 'Major revision'),
    rechazar: L('Rechazar', 'Reject'),
  };
  const fileKind = (name) =>
    /\.pdf$/i.test(name) ? 'pdf' : /\.(md|txt)$/i.test(name) ? 'doc' : CODE.test(name) ? 'code' : 'data';
  const MANAGER = /Mac/.test(navigator.platform)
    ? L('Mostrar en el Finder', 'Show in Finder')
    : /Win/.test(navigator.platform)
      ? L('Mostrar en el Explorador', 'Show in File Explorer')
      : L('Mostrar la carpeta', 'Show the folder');

  function highlight(text, q) {
    const words = terms(q);
    const src = String(text ?? '');
    if (!words.length) return esc(src);
    const folded = fold(src);
    if (folded.length !== src.length) return esc(src);
    const on = new Array(src.length).fill(false);
    for (const w of words)
      for (let i = folded.indexOf(w); i >= 0; i = folded.indexOf(w, i + w.length))
        on.fill(true, i, i + w.length);
    let out = '';
    for (let i = 0; i < src.length; i++) {
      if (on[i] && !on[i - 1]) out += '<mark class="q">';
      out += esc(src[i]);
      if (on[i] && !on[i + 1]) out += '</mark>';
    }
    return out;
  }
  function shelfGroup(d) {
    const n = daysAgo(d);
    if (n <= 0) return L('Hoy', 'Today');
    if (n === 1) return L('Ayer', 'Yesterday');
    if (n < 7) return L('Esta semana', 'This week');
    const month = cap(dateFormat({ month: 'long' }).format(d));
    return thisYear(d) ? month : L(`${month} de ${d.getFullYear()}`, `${month} ${d.getFullYear()}`);
  }
  function shelfWhen(d) {
    const n = daysAgo(d);
    const time = dateFormat({ hour: '2-digit', minute: '2-digit' }).format(d);
    if (n <= 1) return time;
    if (n < 7)
      return `${dateFormat({ weekday: 'short' }).format(d).replace('.', '')} ${d.getDate()}, ${time}`;
    return dateFormat({ day: 'numeric', month: 'short', ...(thisYear(d) ? {} : { year: 'numeric' }) })
      .format(d)
      .replace('.', '');
  }
  const recOf = (p) =>
    p.fallido
      ? `<span class="r-fallido">${L('No se pudo leer', 'Could not be read')}</span>`
      : `<span class="r-${esc(p.rec)}">${esc(REC_ONE[p.rec] || p.rec)}</span>`;
  const markOf = ([v, c, d]) => `<i class="v-${esc(v)} c-${esc(c)}${d < 0 ? '' : d ? ' m' : ' o'}"></i>`;
  const fingerprint = (papers) =>
    `<span class="fp" aria-hidden="true">${papers.map((p) => `<span>${p.fallido ? '<i class="fail"></i>' : p.marcas.map(markOf).join('')}</span>`).join('')}</span>`;
  function claimsText(papers) {
    const all = papers.flatMap((p) => p.marcas);
    if (!all.length) return '';
    const n = (v) => all.filter((m) => m[0] === v).length;
    return L(
      `${all.length} ${pl(all.length, 'afirmación', 'afirmaciones')}. Verificadas: ${n('verificada')}; contradichas: ${n('contradicha')}; no evaluables: ${n('no_evaluable')}.`,
      `${all.length} ${pl(all.length, 'claim', 'claims')}. Verified: ${n('verificada')}; contradicted: ${n('contradicha')}; cannot be assessed: ${n('no_evaluable')}.`,
    );
  }

  shelfBox.innerHTML = `<div class="top"><h2 id="reviews-title">${L('Revisiones', 'Reviews')}</h2><button class="round" type="button" data-close aria-label="${L('Cerrar', 'Close')}">${icon('close')}</button></div>
    <label class="find">${icon('search')}<span class="sr">${L('Buscar en las revisiones', 'Search the reviews')}</span><input type="search" id="shelf-q" placeholder="${L('Buscar', 'Search')}" autocomplete="off" spellcheck="false"></label>
    <div class="tree"></div>
    <div class="bottom"><button type="button" data-adopt>${icon('addfolder')}<span>${L('Abrir otra carpeta…', 'Open another folder…')}</span></button><button type="button" class="where" data-where hidden></button></div>`;
  const shelfQuery = $('#shelf-q', shelfBox);

  async function loadShelf() {
    const data = await api('/api/biblioteca');
    for (const r of data.revisiones) {
      r.date = new Date(r.inicio);
      const dated = !Number.isNaN(r.date.getTime());
      r.group = dated ? shelfGroup(r.date) : L('Sin fecha', 'Undated');
      r.when = dated ? shelfWhen(r.date) : '';
      r.name = listNames(r.articulos.map((p) => p.corto)) || r.id;
      r.about = [
        PROVIDERS[r.proveedor] || r.proveedor,
        r.carpeta,
        r.repeticion
          ? L('repetición sin coste', 'free replay')
          : r.proveedor === 'local'
            ? L('sin coste', 'no cost')
            : usd(Number(r.coste) || 0),
      ].filter(Boolean);
      r.loose = r.archivos.map((path) => ({ path, name: path }));
      for (const p of r.articulos)
        p.files = p.archivos.map((path) => ({
          path,
          name: path
            .split('/')
            .slice(path.startsWith('entrada/') ? 2 : 1)
            .join('/'),
        }));
      r.allFiles = [...r.loose, ...r.articulos.flatMap((p) => p.files)];
      r.hay = fold(
        [
          r.name,
          ...r.about,
          ...r.articulos.map(
            (p) =>
              `${p.corto} ${p.titulo} ${p.campo} ${p.fallido ? L('no se pudo leer', 'could not be read') : REC_ONE[p.rec] || ''}`,
          ),
          r.group,
          r.when,
          dated ? dateFormat({ day: 'numeric', month: 'long', year: 'numeric' }).format(r.date) : '',
          ...r.allFiles.map((f) => f.name),
        ].join(' '),
      );
    }
    shelf.data = data;
    const where = $('[data-where]', shelfBox);
    const tail = data.carpeta.split(/[\\/]/).filter(Boolean).slice(-2).join('/');
    where.hidden = false;
    where.title = data.carpeta;
    where.setAttribute(
      'aria-label',
      L(
        `${MANAGER}: la carpeta de las revisiones, ${data.carpeta}`,
        `${MANAGER}: the reviews folder, ${data.carpeta}`,
      ),
    );
    where.innerHTML = `${icon('reveal')}<span>${esc(tail)}</span>`;
  }

  const fileRow = (f, q) =>
    `<li><button type="button" data-file="${esc(f.path)}" title="${esc(f.path)}">${icon(fileKind(f.name))}<span>${highlight(f.name, q)}</span></button></li>`;
  const moreRow = (p) =>
    p.mas
      ? `<li><button type="button" data-reveal>${icon('reveal')}<span class="more">${L(`y ${p.mas} ${pl(p.mas, 'archivo más', 'archivos más')}`, `and ${p.mas} more ${pl(p.mas, 'file', 'files')}`)}</span></button></li>`
      : '';
  function shelfReview(r, q) {
    const hit = (f) => q && fold(f.name).includes(fold(q));
    const single = r.articulos.length === 1;
    const papers = r.articulos
      .map((p) => {
        const list = `<ul class="fl">${p.files.map((f) => fileRow(f, q)).join('')}${moreRow(p)}</ul>`;
        return single
          ? list
          : `<details class="pp"${p.files.some(hit) ? ' open' : ''}><summary>${icon('right')}<span>${highlight(p.corto, q)}</span><small>${recOf(p)}</small></summary>${list}</details>`;
      })
      .join('');
    const open = shelf.open.has(r.id) || r.allFiles.some(hit);
    return `<details class="rv" data-id="${esc(r.id)}"${open ? ' open' : ''}>
      <summary>${icon('right')}<b>${highlight(r.name, q)}</b><time datetime="${esc(r.inicio)}">${esc(r.when)}</time><small class="about">${r.about.map((x) => highlight(x, q)).join(' · ')}</small>${fingerprint(r.articulos)}<span class="sr">${claimsText(r.articulos)}</span></summary>
      <div class="in">
        <div class="acts"><button class="go" type="button" data-open>${icon('arrow')}${L('Abrir', 'Open')}</button><button class="ico" type="button" data-reveal aria-label="${esc(MANAGER)}" title="${esc(MANAGER)}">${icon('reveal')}</button><button class="ico danger" type="button" data-trash aria-label="${L('Mover a la papelera', 'Move to the trash')}" title="${L('Mover a la papelera', 'Move to the trash')}">${icon('trash')}</button></div>
        ${single ? `<p class="rec">${recOf(r.articulos[0])}</p>` : ''}${papers}${r.loose.length ? `<ul class="fl loose">${r.loose.map((f) => fileRow(f, q)).join('')}</ul>` : ''}
      </div>
    </details>`;
  }
  function paintShelf() {
    const q = shelfQuery.value.trim();
    const words = terms(q);
    const list = shelf.data.revisiones.filter((r) => words.every((w) => r.hay.includes(w)));
    const groups = [];
    for (const r of list) {
      if (!groups.length || groups.at(-1).name !== r.group) groups.push({ name: r.group, items: [] });
      groups.at(-1).items.push(r);
    }
    $('.tree', shelfBox).innerHTML = list.length
      ? groups.map((g) => `<h3>${esc(g.name)}</h3>${g.items.map((r) => shelfReview(r, q)).join('')}`).join('')
      : `<p class="none">${q ? L(`Nada con «${esc(q)}».`, `Nothing matches “${esc(q)}”.`) : L('Aún no hay revisiones guardadas.', 'No saved reviews yet.')}</p>`;
  }
  async function openShelf() {
    if (live()) return;
    try {
      await loadShelf();
    } catch (error) {
      return say(esc(error.message));
    }
    if (state.review) shelf.open.add(state.review.id);
    shelfQuery.value = '';
    paintShelf();
    if (!shelfBox.open) shelfBox.showModal();
    shelfQuery.focus();
  }
  async function refreshShelf() {
    const had = (state.status?.revisiones || []).length > 0;
    await Promise.all([refreshStatus(), loadShelf().catch(() => {})]);
    if (shelfBox.open && shelf.data) paintShelf();
    const has = (state.status?.revisiones || []).length > 0;
    if (document.body.dataset.view === 'cover' && had !== has) render();
    else renderBar();
  }

  let toastTimer;
  function say(html, undo) {
    clearTimeout(toastTimer);
    const host = shelfBox.open ? shelfBox : document.body;
    if (toast.matches(':popover-open')) toast.hidePopover();
    if (toast.parentElement !== host) host.append(toast);
    toast.innerHTML = `<span>${html}</span>${undo ? `<button type="button">${icon('undo')}${L('Deshacer', 'Undo')}</button>` : ''}`;
    toast.showPopover();
    if (undo)
      $('button', toast).addEventListener(
        'click',
        () => {
          toast.hidePopover();
          undo();
        },
        { once: true },
      );
    toastTimer = setTimeout(() => toast.matches(':popover-open') && toast.hidePopover(), undo ? 7000 : 4500);
  }
  const attempt = async (fn) => {
    try {
      await fn();
    } catch (error) {
      say(esc(error.message));
    }
  };

  async function trashReview(r) {
    const path = `/api/revisiones/${encodeURIComponent(r.id)}`;
    await attempt(async () => {
      const done = await api(`${path}/papelera`, { method: 'POST' });
      shelf.open.delete(r.id);
      if (state.review?.id === r.id && !live()) {
        state.review = null;
        render();
      }
      await refreshShelf();
      const back = async () =>
        attempt(async () => {
          await api(`${path}/recuperar`, { method: 'POST' });
          shelf.open.add(r.id);
          await refreshShelf();
        });
      say(
        done.deshacer
          ? L(`<b>${esc(r.name)}</b> está en la papelera.`, `<b>${esc(r.name)}</b> is in the trash.`)
          : L(
              `<b>${esc(r.name)}</b> está en la papelera de reciclaje.`,
              `<b>${esc(r.name)}</b> is in the recycle bin.`,
            ),
        done.deshacer ? back : null,
      );
    });
  }

  const isSavedReview = (items) =>
    items.length === 1 &&
    items[0].kind === 'folder' &&
    items[0].files.some((f) => f.path === `${items[0].name}/coleccion.json`);
  async function adopt(items) {
    if (!items.length) return;
    const name = items[0].name;
    if (!isSavedReview(items))
      return say(
        L(
          `<b>${esc(name)}</b> no es una revisión de basis: le falta <code>coleccion.json</code>. Para revisar artículos, suéltalos en la portada.`,
          `<b>${esc(name)}</b> is not a basis review: it has no <code>coleccion.json</code>. To review papers, drop them on the cover.`,
        ),
      );
    const button = $('[data-adopt]', shelfBox);
    const label = $('span', button);
    const files = items[0].files;
    button.disabled = true;
    try {
      const { id } = await api('/api/revisiones', { method: 'POST' });
      let sent = 0;
      for (const f of files) {
        sent += 1;
        label.textContent = L(`Copiando ${sent} de ${files.length}…`, `Copying ${sent} of ${files.length}…`);
        await api(`/api/revisiones/${encodeURIComponent(id)}/archivos?ruta=${encodeURIComponent(f.path)}`, {
          method: 'PUT',
          body: f.file,
        });
      }
      const done = await api(`/api/revisiones/${encodeURIComponent(id)}/adoptar`, { method: 'POST' });
      shelf.open.add(done.id);
      if (shelfBox.open) await refreshShelf();
      else {
        await refreshShelf();
        await openShelf();
      }
      $(`.rv[data-id="${CSS.escape(done.id)}"]`, shelfBox)?.scrollIntoView({ block: 'nearest' });
      say(
        L(`<b>${esc(name)}</b> ya está con tus revisiones.`, `<b>${esc(name)}</b> is now with your reviews.`),
      );
    } catch (error) {
      say(esc(error.message));
    } finally {
      button.disabled = false;
      label.textContent = L('Abrir otra carpeta…', 'Open another folder…');
    }
  }

  shelfQuery.addEventListener('input', paintShelf);
  shelfBox.addEventListener(
    'toggle',
    (e) => {
      const d = e.target;
      if (d.classList?.contains('rv')) {
        if (d.open) shelf.open.add(d.dataset.id);
        else shelf.open.delete(d.dataset.id);
      }
    },
    true,
  );
  shelfBox.addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b || b.closest('#toast')) return;
    if (b.hasAttribute('data-close')) return shelfBox.close();
    if (b.hasAttribute('data-adopt')) return pick('folder', adopt);
    if (b.hasAttribute('data-where')) return attempt(() => api('/api/carpeta', { method: 'POST' }));
    const box = b.closest('.rv');
    const r = box && shelf.data?.revisiones.find((x) => x.id === box.dataset.id);
    if (!r) return;
    const path = `/api/revisiones/${encodeURIComponent(r.id)}`;
    if (b.hasAttribute('data-open')) {
      shelfBox.close();
      return openSaved(r.id);
    }
    if (b.hasAttribute('data-reveal')) return attempt(() => api(`${path}/mostrar`, { method: 'POST' }));
    if (b.hasAttribute('data-trash')) return trashReview(r);
    if (b.dataset.file) {
      return attempt(async () => {
        const done = await api(`${path}/abrir?ruta=${encodeURIComponent(b.dataset.file)}`, {
          method: 'POST',
        });
        if (done.accion === 'mostrado')
          say(
            L(
              `basis no abre <b>${esc(b.dataset.file.split('/').pop())}</b> porque podría ejecutarse: te lo muestra en su carpeta.`,
              `basis does not open <b>${esc(b.dataset.file.split('/').pop())}</b> because it could run: it shows it in its folder instead.`,
            ),
          );
      });
    }
  });

  function dropZone(zone, onItems, page = false) {
    const target = page ? document : zone;
    const marker = page ? document.documentElement : zone;
    const flag = 'dragging';
    let depth = 0;
    const hasFiles = (e) => [...(e.dataTransfer?.types || [])].includes('Files');
    target.addEventListener('dragenter', (e) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      if (depth++ === 0) marker.classList.add(flag);
    });
    target.addEventListener('dragover', (e) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      e.dataTransfer.dropEffect = live() ? 'none' : 'copy';
    });
    target.addEventListener('dragleave', (e) => {
      if (!hasFiles(e)) return;
      if (--depth <= 0) {
        depth = 0;
        marker.classList.remove(flag);
      }
    });
    target.addEventListener('drop', async (e) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      if (page) e.stopPropagation();
      depth = 0;
      marker.classList.remove(flag);
      if (live()) return;
      onItems(await dropped(e.dataTransfer));
    });
  }
  dropZone(
    document.body,
    (items) => {
      if (!items.length) return;
      if (isSavedReview(items)) return adopt(items);
      if (shelfBox.open) shelfBox.close();
      wait(items);
    },
    true,
  );

  document.addEventListener('click', (e) => {
    const t = e.target.closest('button, a');
    if (!t || t.closest('#add-menu, #key, #reviews, #toast')) return;
    if (t.matches('.brand')) {
      e.preventDefault();
      return home();
    }
    const act = t.dataset.action;
    if (act === 'choose') return pick('files', wait);
    if (t.dataset.pick) return pick(t.dataset.pick, wait);
    if (t.dataset.remove) return remove(+t.dataset.remove);
    if (act === 'add') return openMenu(t);
    if (act === 'send') return send();
    if (act === 'discard') return discard();
    if (t.id === 'key-button' || act === 'key') return openKey();
    if (t.id === 'new-button') return live() ? stop(t) : home();
    if (act === 'reviews') return openShelf();
  });

  document.addEventListener('keydown', (e) => {
    if (inField(e) || keyBox.open || shelfBox.open || sending) return;
    if (e.key.toLowerCase() === 'n' && !live()) {
      e.preventDefault();
      pick('files', wait);
    }
  });
  addEventListener('scroll', () => document.body.classList.toggle('scrolled', scrollY > 4), {
    passive: true,
  });

  Promise.all([refreshStatus(), vault()]).then(([, kept]) => {
    if (kept?.length && !state.status?.en_curso) pending = kept;
    render();
    if (state.status?.en_curso) follow(state.status.en_curso);
    const asked = location.hash.slice(1);
    if (asked) history.replaceState(null, '', location.pathname + location.search);
    if (asked === 'clave') openKey();
  });
})();
