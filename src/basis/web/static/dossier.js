(() => {
  const D = window.BASIS;
  const nf = {};
  const num = (x, d = 0) =>
    (nf[d] ||= new Intl.NumberFormat(basisLocale, {
      minimumFractionDigits: d,
      maximumFractionDigits: d,
    })).format(x);
  const esc = (s) =>
    String(s ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
  const split = (full) => {
    const m = String(full).match(/^(.*?)\s*\((.*)\)$/);
    return m ? { es: m[1], en: m[2] } : { es: full, en: '' };
  };
  const pick = (full) => {
    const s = split(full);
    return L(s.es, s.en || s.es);
  };
  const quoted = (s) => L(`«${s}»`, `“${s}”`);
  const pl = (n, one, many) => (n === 1 ? one : many);
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const joined = (xs) =>
    xs.length > 1 ? `${xs.slice(0, -1).join(', ')}${L(' y ', ' and ')}${xs.at(-1)}` : xs.join('');
  const fmt = {
    usd: (x, d = 2) => `${num(x, d)} USD`,
    s: (x) => {
      x = Math.round(x);
      if (x < 60) return `${x} s`;
      const m = Math.floor(x / 60),
        r = x % 60;
      return r ? `${m} min ${r} s` : `${m} min`;
    },
  };

  const V = {
    verificada: { key: 'verificada', es: 'Verificada', en: 'Verified', cls: 'v-verificada', icon: 'check' },
    contradicha: {
      key: 'contradicha',
      es: 'Contradicha',
      en: 'Contradicted',
      cls: 'v-contradicha',
      icon: 'x',
    },
    no_evaluable: {
      key: 'no_evaluable',
      es: 'No evaluable',
      en: 'Cannot be assessed',
      cls: 'v-no_evaluable',
      icon: 'duda',
    },
  };
  const VORDER = ['verificada', 'contradicha', 'no_evaluable'];
  const REC = [
    { key: 'aceptar', es: 'Aceptar', en: 'Accept' },
    { key: 'revision_menor', es: 'Revisión menor', en: 'Minor revision' },
    { key: 'revision_mayor', es: 'Revisión mayor', en: 'Major revision' },
    { key: 'rechazar', es: 'Rechazar', en: 'Reject' },
  ];
  const CONF = {
    alta: { key: 'alta', es: 'Alta', en: 'High', n: 3 },
    media: { key: 'media', es: 'Media', en: 'Medium', n: 2 },
    baja: { key: 'baja', es: 'Baja', en: 'Low', n: 1 },
  };
  const DATA = {
    verificado: { es: 'Verificado', en: 'Verified', cls: 'v-verificada' },
    discrepancia: { es: 'Falló', en: 'Failed', cls: 'v-contradicha' },
    dudosa: { es: 'Discrepancia sin confirmar', en: 'Unconfirmed mismatch', cls: 'v-pend' },
    descartada: { es: 'Discrepancia descartada', en: 'Mismatch dismissed', cls: 'v-pend' },
    no_ejecutable: { es: 'No se pudo ejecutar', en: 'Could not run', cls: 'v-pend' },
  };
  const STATS = {
    coherente: { es: 'Coherente', en: 'Consistent', cls: 'v-verificada' },
    incoherente: { es: 'Incoherente', en: 'Inconsistent', cls: 'v-contradicha' },
    dudosa: { es: 'Incoherencia sin confirmar', en: 'Unconfirmed inconsistency', cls: 'v-pend' },
    descartada: { es: 'Incoherencia descartada', en: 'Inconsistency dismissed', cls: 'v-pend' },
  };
  const defended = (problem, review) =>
    review === 'confirmado' ? problem : review === 'descartado' ? 'descartada' : 'dudosa';
  const dataState = (d) => (d.status === 'discrepancia' ? defended('discrepancia', d.review) : d.status);
  const statState = (s) => (s.consistent ? 'coherente' : defended('incoherente', s.review));
  const recalcState = (r) =>
    r.matches === true ? 'verificado' : r.matches === false ? defended('discrepancia', r.review) : null;
  const issueOf = (c) => (c.issue.missing ? 'missing' : c.issue.confirmed ? 'confirmed' : 'open');
  const recName = (x) => {
    const r = REC.find((r) => r.key === x.recommendation);
    return r ? L(r.es, r.en) : pick(x.recommendation_label);
  };
  const ROLE = {
    'a favor': { key: 'a favor', es: 'A favor', en: 'For', cls: 'ro-favor' },
    'en contra': { key: 'en contra', es: 'En contra', en: 'Against', cls: 'ro-contra' },
    contexto: { key: 'contexto', es: 'Contexto', en: 'Context', cls: 'ro-contexto' },
  };
  const STAT = {
    intervalo: L('Intervalo de confianza', 'Confidence interval'),
    porcentaje: L('Porcentaje', 'Percentage'),
    z: L('Estadístico Z', 'Z statistic'),
    p_desde_ic: L('Valor P desde el intervalo', 'P value from the interval'),
  };

  const papers = D.papers;
  const byCode = new Map(papers.map((p) => [p.code, p]));
  const mainFile = byCode.get(D.paper)?.main ?? null;
  const fileLabel = (file) => (file === mainFile ? L('Artículo', 'Paper') : String(file).split('/').pop());

  const tally = (p) => {
    const t = { verificada: 0, contradicha: 0, no_evaluable: 0, confirmed: 0, open: 0, missing: 0 };
    for (const c of p.claims) {
      t[c.verdict]++;
      if (c.issue) t[issueOf(c)]++;
    }
    t.data = { verificado: 0, discrepancia: 0, dudosa: 0, descartada: 0, no_ejecutable: 0 };
    for (const d of p.data) t.data[dataState(d)]++;
    t.stats = { coherente: 0, incoherente: 0, dudosa: 0, descartada: 0 };
    for (const s of p.stats) t.stats[statState(s)]++;
    const gaps = [...p.reporting, ...p.unconfirmed];
    const issues = gaps.filter((r) => r.category !== 'informacion_faltante');
    t.gaps = {
      problema: issues.filter((r) => r.status === 'confirmado').length,
      duda: issues.filter((r) => r.status !== 'confirmado').length,
      faltante: gaps.length - issues.length,
    };
    return t;
  };
  const pagesOf = (p) => {
    const m = new Map();
    const add = (q, claim, kind) => {
      if (!q?.img) return;
      if (!m.has(q.img)) m.set(q.img, { img: q.img, ...D.pageInfo[q.img], marks: [] });
      m.get(q.img).marks.push({ q, claim, kind });
    };
    for (const c of p.claims) {
      add(c.quote, c, 'afirmacion');
      for (const e of c.evidence) add(e, c, e.role);
    }
    for (const d of p.data) add(d.where, null, 'dato');
    for (const s of p.stats) add(s.where, null, 'estadistica');
    for (const x of p.corrections) add(x.where, null, 'correccion');
    return [...m.values()].sort((a, b) =>
      a.file === b.file
        ? a.page - b.page
        : a.file === mainFile
          ? -1
          : b.file === mainFile
            ? 1
            : a.file.localeCompare(b.file),
    );
  };

  const src = (img) => {
    const p = D.pageInfo[img];
    return `/api/revisiones/${encodeURIComponent(D.id)}/pagina?articulo=${encodeURIComponent(p.folder)}&archivo=${encodeURIComponent(p.file)}&p=${p.page}`;
  };
  const bounds = (boxes) =>
    boxes.reduce(
      (b, [x0, t, x1, bo]) => [Math.min(b[0], x0), Math.min(b[1], t), Math.max(b[2], x1), Math.max(b[3], bo)],
      [Infinity, Infinity, -Infinity, -Infinity],
    );

  const columns = (boxes, w) => {
    const side = ([x0, , x1]) => (x1 < w * 0.56 ? 'l' : x0 > w * 0.44 ? 'r' : 'w');
    const groups = [];
    for (const box of boxes) {
      const s = side(box);
      if (groups.at(-1)?.s === s) groups.at(-1).boxes.push(box);
      else groups.push({ s, boxes: [box] });
    }
    return groups.length > 1 && groups.every((g) => g.s !== 'w') ? groups.map((g) => g.boxes) : [boxes];
  };

  function crop(q, opts = {}) {
    if (!q?.img || !q.boxes?.length) return '';
    const parts = columns(q.boxes, D.pageInfo[q.img].w);
    return parts.map((boxes) => cropOne({ ...q, boxes }, opts)).join('');
  }

  function cropOne(q, { pad = 14, cls = '', label = '' } = {}) {
    const info = D.pageInfo[q.img];
    const [x0, t, x1, b] = bounds(q.boxes);
    const vx = Math.max(0, x0 - pad);
    const vw = Math.min(info.w, x1 + pad) - vx;
    const vy = Math.max(0, t - pad * 1.6);
    const vh = Math.min(info.h, b + pad * 1.6) - vy;
    const rects = q.boxes
      .map(
        ([a, c, d, e]) =>
          `<rect x="${a - 1.5}" y="${c - 0.5}" width="${d - a + 3}" height="${e - c + 1}" rx="2"/>`,
      )
      .join('');
    return `<svg class="crop ${cls}" viewBox="${vx} ${vy} ${vw} ${vh}" role="img" aria-label="${esc(label || L(`Fragmento de ${q.where}`, `Excerpt from ${q.where}`))}"><image href="${src(q.img)}" width="${info.w}" height="${info.h}"/>${rects}</svg>`;
  }

  function sheet(img, marks = [], { cls = '', lazy = true } = {}) {
    const info = D.pageInfo[img];
    const rects = marks
      .map((m) =>
        m.q.boxes
          .map(
            ([a, c, d, e]) =>
              `<rect class="${m.cls || ''}" data-claim="${esc(m.id || '')}" x="${a - 1.5}" y="${c - 0.5}" width="${d - a + 3}" height="${e - c + 1}" rx="2"/>`,
          )
          .join(''),
      )
      .join('');
    return `<figure class="sheet ${cls}" style="aspect-ratio:${info.w}/${info.h}"><img src="${src(img)}" alt="${esc(`${fileLabel(info.file)}, ${L('página', 'page')} ${info.page}`)}"${lazy ? ' loading="lazy"' : ''} decoding="async" width="${info.w}" height="${info.h}"><svg viewBox="0 0 ${info.w} ${info.h}" preserveAspectRatio="none" aria-hidden="true">${rects}</svg></figure>`;
  }

  function named(text, { link = true } = {}) {
    const ref = (code, claim) => {
      const p = byCode.get(code);
      if (!p) return null;
      const inner = `${esc(p.name)}${claim ? `<small>${esc(claim)}</small>` : ''}`;
      return link && code !== D.paper
        ? `<a class="ref" href="/revision/${encodeURIComponent(D.id)}/${encodeURIComponent(code)}/dossier">${inner}</a>`
        : `<span class="ref">${inner}</span>`;
    };
    return esc(text).replace(
      /(?<![\w.,=-])(\d{2})-(A\d+)\b|(?<![\w.,=-])(?:\b(del|al|el)\s)?\b(0\d)\b(?![.,]?\d|-)/gi,
      (m, code, claim, article, bare) => {
        if (code) return ref(code, claim) ?? m;
        const r = ref(bare);
        if (!r) return m;
        const lead =
          !article || /^el$/i.test(article) ? '' : `${article[0]}${/^del$/i.test(article) ? 'e' : ''} `;
        return lead + r;
      },
    );
  }

  const ICONS = {
    check: '<path d="M5 12.5 9.8 17 19 7.5"/>',
    x: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    duda: '<circle cx="12" cy="12" r="8.5"/><path d="M9.7 9.6a2.4 2.4 0 1 1 3.3 2.2c-.6.3-1 .8-1 1.4v.6"/><circle cx="12" cy="16.6" r=".4" fill="currentColor"/>',
    mayor:
      '<path d="M12 4.2 20.6 19H3.4z"/><path d="M12 10v4"/><circle cx="12" cy="16.6" r=".4" fill="currentColor"/>',
    cita: '<path d="M5 7h5v5c0 2.8-1.4 4.6-4 5.5M14 7h5v5c0 2.8-1.4 4.6-4 5.5"/>',
    der: '<path d="m9.5 6 6 6-6 6"/>',
    izq: '<path d="m14.5 6-6 6 6 6"/>',
    abajo: '<path d="m6 9.5 6 6 6-6"/>',
    arriba: '<path d="m6 14.5 6-6 6 6"/>',
    flecha: '<path d="M4.5 12h15M13.5 6l6 6-6 6"/>',
    reloj: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    coste:
      '<circle cx="12" cy="12" r="8.5"/><path d="M14.6 9.4c-.5-.9-1.4-1.4-2.6-1.4-1.5 0-2.6.8-2.6 2s1.1 1.7 2.6 2 2.6.8 2.6 2-1.1 2-2.6 2c-1.2 0-2.1-.5-2.6-1.4M12 6.5V8M12 16v1.5"/>',
    datos:
      '<ellipse cx="12" cy="6.5" rx="7" ry="2.8"/><path d="M5 6.5v11c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8v-11M5 12c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8"/>',
    sigma: '<path d="M17 5.5H7.5l5.5 6.5-5.5 6.5H17"/>',
    pregunta:
      '<path d="M4.5 5.5h15v10.5h-9l-4.5 3.5v-3.5H4.5z"/><path d="M10.4 8.8a1.8 1.8 0 1 1 2.5 1.7c-.5.2-.9.6-.9 1.1v.3"/><circle cx="12" cy="13.7" r=".35" fill="currentColor"/>',
    enlace:
      '<path d="M10.5 13.5a3.5 3.5 0 0 0 5 0l3-3a3.5 3.5 0 0 0-5-5l-1 1M13.5 10.5a3.5 3.5 0 0 0-5 0l-3 3a3.5 3.5 0 0 0 5 5l1-1"/>',
    cerrar: '<path d="M7 7l10 10M17 7 7 17"/>',
    hueco: '<rect x="4.5" y="4.5" width="15" height="15" rx="2.5" stroke-dasharray="3 2.6"/>',
    lista:
      '<path d="M9 6.5h10.5M9 12h10.5M9 17.5h10.5"/><circle cx="5" cy="6.5" r=".9" fill="currentColor"/><circle cx="5" cy="12" r=".9" fill="currentColor"/><circle cx="5" cy="17.5" r=".9" fill="currentColor"/>',
    pagina:
      '<path d="M7 3.5h6.5l4.5 4.5v10.5a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-13a2 2 0 0 1 2-2z"/><path d="M13.5 3.5V8H18"/>',
    balanza:
      '<path d="M12 4.5v15M7.5 19.5h9M5 7.5h14M12 4.5l-1 3M12 4.5l1 3"/><path d="M5 7.5 2.8 13a2.4 2.4 0 0 0 4.4 0zM19 7.5 16.8 13a2.4 2.4 0 0 0 4.4 0z"/>',
    coleccion:
      '<rect x="3.5" y="5.5" width="7" height="13" rx="1.5"/><rect x="13.5" y="5.5" width="7" height="13" rx="1.5"/><path d="M10.5 12h3"/>',
    lupa: '<circle cx="10.8" cy="10.8" r="6"/><path d="m19.5 19.5-4.4-4.4"/>',
    sol: '<circle cx="12" cy="12" r="3.8"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4"/>',
    luna: '<path d="M19.5 14.5A8 8 0 0 1 9.5 4.5a7.5 7.5 0 1 0 10 10z"/>',
    panel: '<rect x="3.5" y="4.5" width="17" height="15" rx="2.5"/><path d="M12 4.5v15"/>',
    rejilla:
      '<rect x="4" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5"/>',
    rayo: '<path d="M13 3.5 5.5 13.5H12l-1 7 7.5-10H12z"/>',
  };
  const sprite = () => {
    if (document.getElementById('basis-sprite')) return;
    const s = `<svg id="basis-sprite" xmlns="http://www.w3.org/2000/svg" style="display:none">${Object.entries(
      ICONS,
    )
      .map(([k, v]) => `<symbol id="i-${k}" viewBox="0 0 24 24">${v}</symbol>`)
      .join('')}</svg>`;
    document.body.insertAdjacentHTML('afterbegin', s);
  };
  const icon = (n, cls = '') => `<svg class="i ${cls}" aria-hidden="true"><use href="#i-${n}"/></svg>`;

  window.R = {
    D,
    papers,
    byCode,
    mainFile,
    fileLabel,
    V,
    VORDER,
    REC,
    CONF,
    DATA,
    STATS,
    ROLE,
    STAT,
    num,
    esc,
    quoted,
    pl,
    cap,
    joined,
    fmt,
    dataState,
    statState,
    recalcState,
    issueOf,
    recName,
    tally,
    pagesOf,
    crop,
    sheet,
    named,
    sprite,
    icon,
  };
})();

(() => {
  const R = window.R;
  const {
    D,
    papers,
    byCode,
    V,
    CONF,
    ROLE,
    STAT,
    DATA,
    STATS,
    esc,
    quoted,
    cap,
    fmt,
    tally,
    pagesOf,
    crop,
    sheet,
    named,
    sprite,
    icon,
  } = R;
  sprite();

  const p = byCode.get(D.paper) || papers[0];
  const T = tally(p);

  const ICON = {
    back: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    how: '<rect x="7" y="7" width="10" height="10" rx="2.2"/><path d="M10 4v3M14 4v3M10 17v3M14 17v3M4 10h3M4 14h3M17 10h3M17 14h3"/>',
    down: '<path d="M7 10l5 5 5-5"/>',
    arrow: '<path d="M7 17 17 7M8.5 7H17v8.5"/>',
    to: '<path d="M5 12h13M13 7l5 5-5 5"/>',
  };
  const ic = (k) => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${ICON[k]}</svg>`;
  const pips = (key) =>
    `<span class="pips" aria-hidden="true">${[1, 2, 3].map((k) => `<i${k <= CONF[key].n ? ' class="on"' : ''}></i>`).join('')}</span>`;
  const conf = (key) =>
    `<span class="cf">${pips(key)}${L(`confianza ${CONF[key].es.toLowerCase()}`, `${CONF[key].en.toLowerCase()} confidence`)}</span>`;
  const label = (x) => L(`<b>${esc(x.es)}</b> <small>(${esc(x.en)})</small>`, `<b>${esc(x.en)}</b>`);
  const vword = (v) =>
    L(
      `<span class="vw"><b>${esc(V[v].es)}</b> (${esc(V[v].en)})</span>`,
      `<span class="vw"><b>${esc(V[v].en)}</b></span>`,
    );
  const rec = R.recName(p);
  const base = `/revision/${encodeURIComponent(D.id)}`;
  const article = `${base}/${encodeURIComponent(p.code)}`;

  const quotes = [];
  const qref = (q) => {
    let k = quotes.indexOf(q);
    if (k < 0) k = quotes.push(q) - 1;
    return k;
  };

  function bar() {
    const el = document.getElementById('bar');
    const multi = papers.length > 1;
    const backTo = L('Volver al artículo', 'Back to the paper');
    el.innerHTML = `<a class="back" href="${article}" aria-label="${backTo}" data-tip="${backTo}">${ic('back')}</a>
      <a class="brand" href="/"><span class="hl v-verificada">basis</span></a>
      ${multi ? `<button class="switch" type="button" popovertarget="pop-papers" aria-label="${esc(p.name)}. ${L('Cambiar de artículo', 'Switch paper')}">${esc(p.name)}${ic('down')}</button>` : ''}
      <span class="fill"></span>
      <p class="run">${esc(basisRun(p.seconds, p.cost, p.how, fmt.s, fmt.usd))}</p>
      <button class="q" type="button" popovertarget="pop-hecho" aria-label="${L('Cómo se hizo la revisión', 'How the review was made')}">${ic('how')}<span>${L('Cómo se hizo', 'How it was made')}</span></button>`;
    const pops = document.createElement('div');
    pops.innerHTML = `<div popover class="drop" id="pop-hecho">${basisHecho(p.how)}</div>
      ${multi ? `<div popover class="drop" id="pop-papers">${papers.map((x) => `<a href="${base}/${encodeURIComponent(x.code)}${x.failed ? '' : '/dossier'}"${x.failed ? '' : ` class="r-${esc(x.recommendation)}"`}${x === p ? ' aria-current="page"' : ''}><b>${esc(x.code)}</b><span class="nm">${esc(x.name)}</span><span class="rc">${x.failed ? L('No se pudo revisar', 'Could not be reviewed') : esc(R.recName(x))}</span></a>`).join('')}</div>` : ''}`;
    document.body.append(...pops.children);
  }

  const plain = (x) =>
    String(x || '')
      .toLowerCase()
      .replace(/^\d+[_\s-]*/, '')
      .replace(/[_\s]+/g, ' ')
      .trim();
  function head(el, { title = true, rec: showRec = true } = {}) {
    el.innerHTML = `<p class="ptop"><span class="code">${esc(p.code)}</span><span>${esc(p.field)}</span></p>
      <h1 class="pname">${esc(p.name)}</h1>
      ${title && plain(p.title) !== plain(p.name) ? `<p class="ptit">${esc(p.title)}</p>` : ''}
      ${showRec ? `<p class="recline r-${esc(p.recommendation)}"><span class="rl">${esc(rec)}</span>${conf(p.confidence)}</p>` : ''}`;
  }

  const capped = (html) =>
    html.replace(/<svg class="crop([^"]*)" viewBox="([\d.-]+) ([\d.-]+) ([\d.-]+)/g, (m, c, x, y, w) => {
      const nx = +x >= 10 ? +x + 10 : +x,
        nw = +w - (nx - +x) - 10;
      return `<svg class="crop${c}" style="max-inline-size:${Math.round(nw * 1.7)}px" viewBox="${nx} ${y} ${nw}`;
    });
  const fig = (q, { cap: c = true, text = false } = {}) => {
    if (!q?.img)
      return q?.text
        ? `<figure class="qfig"><blockquote class="qtext">${quoted(esc(q.text))}</blockquote>${c && q.where ? `<figcaption><b>${esc(q.where)}</b></figcaption>` : ''}</figure>`
        : '';
    const k = qref(q);
    return `<figure class="qfig"><button type="button" data-q="${k}" aria-label="${L('Ver', 'View')} ${esc(q.where)}">${capped(crop(q, { label: q.text }))}</button>${c ? `<figcaption><b>${esc(q.where)}</b></figcaption>` : ''}</figure>`;
  };

  const WHY = {
    confirmado: L('Por qué se mantiene', 'Why it stands'),
    descartado: L('Por qué se descartó', 'Why it was dismissed'),
    incierto: L('Por qué queda la duda', 'Why the doubt remains'),
  };
  const defense = (text, outcome) =>
    text && WHY[outcome]
      ? `<div class="def"><p class="lbl">${WHY[outcome]}</p><p class="serif">${named(text)}</p></div>`
      : '';
  const issueKind = (o) =>
    o.missing
      ? L('Información faltante', 'Missing information')
      : o.confirmed
        ? L('Problema confirmado', 'Confirmed problem')
        : L('Duda sin confirmar', 'Unconfirmed doubt');
  const finding = (o) =>
    `<div class="obs${o.confirmed ? '' : ' open-q'}"><p class="lbl">${issueKind(o)}${o.major ? L(' · mayor', ' · major') : ''}</p><p class="serif">${named(o.text)}</p>${defense(o.defense, o.status)}</div>`;
  const issue = (c) =>
    `${c.findings.map(finding).join('')}${c.defense ? `<div class="def"><p class="lbl">${L('Revisión del defensor', 'Defender’s review')}</p><p class="serif">${named(c.defense)}</p></div>` : ''}`;
  const alternatives = (c) =>
    c.alternatives.length
      ? `<div class="alt"><p class="lbl">${L('Otras lecturas consideradas', 'Other readings considered')}</p><ul class="fdl few v-pend">${c.alternatives.map((x) => `<li class="serif">${named(x)}</li>`).join('')}</ul></div>`
      : '';
  const spot = (q) =>
    q?.img
      ? `<button class="lnk" type="button" data-q="${qref(q)}">${esc(q.where)}</button>`
      : q?.where
        ? `<span>${esc(q.where)}</span>`
        : '';
  const numbers = (reported, computed, state) =>
    `<p class="dc-num"><span>${L('Artículo', 'Paper')} <b>${esc(reported)}</b></span>${ic('to')}<span>basis <b>${esc(computed || '—')}</b></span>${state ? `<span class="st ${state.cls}">${label(state)}</span>` : ''}</p>`;
  const recalcs = (c) =>
    c.recalcs.length
      ? `<div class="grp"><p class="lbl">${L('Recálculos con las cifras citadas', 'Recalculations from the quoted figures')}</p><ul>${c.recalcs
          .map((r) => {
            const state = R.recalcState(r);
            return `<li class="dc"><p class="dc-goal">${esc(r.description)}</p>
              ${numbers(r.reported, r.computed, state && DATA[state])}
              <p class="dc-meta"><code>${esc(r.expression)}</code></p>
              ${defense(r.defense, r.review)}</li>`;
          })
          .join('')}</ul></div>`
      : '';

  const evidence = (c) => {
    const by = { 'a favor': [], 'en contra': [], contexto: [] };
    c.evidence.forEach((e) => (by[e.role] || by.contexto).push(e));
    return Object.entries(by)
      .filter(([, xs]) => xs.length)
      .map(([role, xs]) => ({
        role,
        label: L(ROLE[role].es, ROLE[role].en),
        cls: ROLE[role].cls,
        items: xs,
      }));
  };

  const data = () => {
    const order = ['discrepancia', 'dudosa', 'no_ejecutable', 'descartada', 'verificado'];
    const rank = (d) => order.indexOf(R.dataState(d));
    return [...p.data]
      .sort((a, b) => rank(a) - rank(b))
      .map((d) => {
        const state = DATA[R.dataState(d)];
        const claim = d.claim ? p.claims[d.claim - 1] : null;
        return `<li class="dc"><p class="dc-goal">${esc(d.goal)}</p>
        ${numbers(d.reported, d.computed, state)}
        ${defense(d.defense, d.review) || (d.note ? `<p class="serif" style="font-size:14.5px">${esc(d.note)}</p>` : '')}
        ${d.error ? `<p class="dc-err">${esc(d.error)}</p>` : ''}
        <p class="dc-meta">${claim ? `<span>${L('Sobre', 'On')} ${esc(claim.id)}</span>` : ''}${spot(d.where)}</p>
        ${d.code?.trim() ? `<details class="dc-code"><summary>${ic('down')}${L('Código', 'Code')}</summary><pre><code>${esc(d.code.trim())}</code></pre></details>` : ''}</li>`;
      })
      .join('');
  };
  const stats = () =>
    p.stats
      .map((s) => {
        const state = STATS[R.statState(s)];
        return `<li class="dc"><p class="dc-goal">${esc(STAT[s.kind] || cap(s.kind))}: ${esc(s.reported)}</p>
    <p class="dc-num"><span>basis <b>${esc(s.recomputed)}</b></span><span class="st ${state.cls}"><b>${esc(L(state.es, state.en))}</b></span></p>
    ${defense(s.defense, s.review) || (s.note ? `<p class="serif" style="font-size:14.5px">${esc(s.note)}</p>` : '')}
    ${s.where?.where ? `<p class="dc-meta">${spot(s.where)}</p>` : ''}</li>`;
      })
      .join('');
  const unchecked = () => p.not_checkable.map((x) => `<li class="serif">${named(x)}</li>`).join('');
  const gapLabel = (r) =>
    r.category === 'informacion_faltante'
      ? L('Información faltante', 'Missing information')
      : r.status === 'confirmado'
        ? L('Problema de reporte', 'Reporting problem')
        : L('Duda sin confirmar', 'Unconfirmed doubt');
  const missingGap = (r) => r.category === 'informacion_faltante';
  const gapList = [
    ...p.reporting.filter((r) => !missingGap(r)),
    ...p.unconfirmed,
    ...p.reporting.filter(missingGap),
  ];
  const gapGroup = (r) => (missingGap(r) ? 'miss' : r.status === 'confirmado' ? 'prob' : 'duda');
  const gaps = () =>
    gapList
      .map(
        (r, i) =>
          `<li class="dc"${i && gapGroup(gapList[i - 1]) !== gapGroup(r) ? ` data-g="${gapGroup(r)}"` : ''}><p class="lbl">${gapLabel(r)} · ${esc(r.topic)}</p><p class="serif">${named(r.description)}</p>${defense(r.defense, r.status)}</li>`,
      )
      .join('');
  const WITHDRAWN = {
    hallazgo: L('Hallazgo', 'Finding'),
    recalculo: L('Recálculo', 'Recalculation'),
    dato: L('Cálculo con los datos', 'Data calculation'),
    estadistica: L('Estadística publicada', 'Published statistic'),
    reporte: L('Reporte', 'Reporting'),
  };
  const withdrawn = () =>
    p.dismissed
      .map(
        (w) =>
          `<li class="dc"><p class="lbl">${WITHDRAWN[w.kind]}${w.claim ? ` · ${esc(w.claim)}` : ''}</p><p class="serif">${named(w.text)}</p>${w.reported === null ? '' : numbers(w.reported, w.computed)}${defense(w.defense, 'descartado')}</li>`,
      )
      .join('');
  const issues = () =>
    `${p.errors.length ? `<div class="grp"><p class="lbl">${L('Durante la revisión', 'During the review')}</p><ul>${p.errors.map((e) => `<li class="dc-err">${esc(e)}</li>`).join('')}</ul></div>` : ''}
    ${p.integrity.length ? `<div class="grp"><p class="lbl">${L('Texto oculto en los archivos', 'Hidden text in the files')}</p><ul>${p.integrity.map((h) => `<li class="dc"><p class="lbl">${esc(h.file)} · ${L('página', 'page')} ${h.page} · ${esc(h.reason)}</p><p class="qtext">${quoted(esc(h.text))}</p></li>`).join('')}</ul></div>` : ''}`;
  const decisive = () =>
    p.basis
      .map((id) => p.claims.find((c) => c.id === id))
      .filter(Boolean)
      .map((c) => {
        const o = c.findings[0];
        return `<li class="dc"><p class="lbl">${esc(c.id)} · ${esc(L(V[c.verdict].es, V[c.verdict].en))}${o ? ` · ${issueKind(o)}${o.major ? L(' · mayor', ' · major') : ''}` : ''}</p><p class="serif">${named(o ? o.text : c.statement)}</p></li>`;
      })
      .join('');
  const resources = () => p.resources.map((x) => `<li class="serif">${named(x)}</li>`).join('');
  const GOT = ['obtenido', 'ya_en_la_carpeta'];
  const cited = () =>
    p.cited
      .map(
        (c) =>
          `<li class="dc"><p class="dc-goal">${esc(c.reference)}</p><p class="dc-num"><span>${esc(c.source)}</span><span>${L('citado en', 'cited in')} ${esc(c.cited_at)}</span><span class="st ${GOT.includes(c.status) ? 'v-verificada' : 'v-pend'}"><b>${esc(cap(c.status_label))}</b></span></p>${c.note || c.files ? `<p class="dc-meta">${[c.files ? L(`${c.files} ${R.pl(c.files, 'archivo', 'archivos')}`, `${c.files} ${R.pl(c.files, 'file', 'files')}`) : '', esc(c.note)].filter(Boolean).join(' · ')}</p>` : ''}</li>`,
      )
      .join('');
  const corrections = () =>
    p.corrections
      .map((x) => `<li class="dc"><p class="serif">${named(x.effect)}</p>${fig(x.where)}</li>`)
      .join('');
  const questions = () => {
    const seen = new Map();
    p.asks.forEach((a) =>
      a.questions.forEach((q) => {
        if (!seen.has(q)) seen.set(q, []);
        seen.get(q).push(a.claim);
      }),
    );
    return [...seen.entries()].map(([q, ids]) => ({ q, ids: ids.filter(Boolean) }));
  };

  const leaf = document.createElement('dialog');
  leaf.className = 'leaf';
  leaf.setAttribute('aria-label', L('Página del artículo', 'Page of the paper'));
  document.body.append(leaf);
  const pages = pagesOf(p);
  let at = 0,
    focus = null;
  function paintLeaf() {
    const pg = pages[at];
    const kindCls = (m) => (m.kind === 'afirmacion' ? V[m.claim.verdict].cls : ROLE[m.kind]?.cls || 'v-pend');
    const marks = pg.marks.map((m) => ({
      q: m.q,
      cls: `${kindCls(m)}${m.q === focus ? ' on' : ''}`,
      id: m.claim?.id || '',
    }));
    leaf.innerHTML = `<div class="leaf-top"><p class="where"><b>${esc(R.fileLabel(pg.file))} · ${L('página', 'page')} ${pg.page}</b> · ${L(`${at + 1} de ${pages.length} páginas citadas`, `${at + 1} of ${pages.length} cited pages`)}</p>
        <button class="x" type="button" data-step="-1" aria-label="${L('Página citada anterior', 'Previous cited page')}"${at ? '' : ' disabled'}>${icon('izq')}</button>
        <button class="x" type="button" data-step="1" aria-label="${L('Página citada siguiente', 'Next cited page')}"${at < pages.length - 1 ? '' : ' disabled'}>${icon('der')}</button>
        <button class="x" type="button" data-close aria-label="${L('Cerrar la página', 'Close the page')}">${icon('cerrar')}</button></div>
      <div class="leaf-body">${sheet(pg.img, marks, { lazy: false })}
        ${focus && pages[at].marks.some((m) => m.q === focus) ? `<div class="leaf-cap"><p class="lbl">${esc(focus.where)}</p><p class="qtext">${quoted(esc(focus.text))}</p></div>` : ''}</div>`;
    if (!focus || !pg.marks.some((m) => m.q === focus))
      leaf.querySelectorAll('.sheet rect').forEach((r) => r.classList.add('on'));
    const on = leaf.querySelector('.sheet rect.on');
    if (on && focus)
      requestAnimationFrame(() => {
        const body = leaf.querySelector('.leaf-body'),
          r = on.getBoundingClientRect(),
          b = body.getBoundingClientRect();
        body.scrollTop += r.top - b.top - b.height / 3;
      });
  }
  leaf.addEventListener('click', (e) => {
    if (e.target === leaf || e.target.closest('[data-close]')) {
      leaf.close();
      return;
    }
    const s = e.target.closest('[data-step]');
    if (s) {
      const step = s.dataset.step;
      at = Math.max(0, Math.min(pages.length - 1, at + +step));
      focus = null;
      paintLeaf();
      (
        leaf.querySelector(`[data-step="${step}"]:not(:disabled)`) ||
        leaf.querySelector('[data-step]:not(:disabled), [data-close]')
      ).focus();
    }
  });
  leaf.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      e.preventDefault();
      leaf.querySelector(`[data-step="${e.key === 'ArrowRight' ? 1 : -1}"]`)?.click();
    }
  });
  const openPage = (q) => {
    const k = pages.findIndex((pg) => pg.img === q?.img);
    at = Math.max(0, k);
    focus = q || null;
    paintLeaf();
    if (!leaf.open) leaf.showModal();
  };
  const openAt = (n) => {
    at = Math.max(0, Math.min(pages.length - 1, n));
    focus = null;
    paintLeaf();
    if (!leaf.open) leaf.showModal();
  };
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-q]');
    if (b && !leaf.contains(b)) {
      e.preventDefault();
      openPage(quotes[+b.dataset.q]);
    }
  });

  bar();
  document.title = `basis · ${p.name} · dossier`;
  window.DS = {
    R,
    p,
    T,
    rec,
    conf,
    vword,
    named,
    fig,
    issue,
    alternatives,
    recalcs,
    evidence,
    data,
    stats,
    unchecked,
    gaps,
    gapList,
    withdrawn,
    issues,
    decisive,
    resources,
    cited,
    corrections,
    questions,
    head,
    pages,
    openAt,
  };
})();

(() => {
  const { R, p, T } = DS;
  const { esc, V, CONF, ROLE, REC } = R;
  const $ = (s, r = document) => r.querySelector(s),
    $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fixed = () => matchMedia('(min-width: 1100px) and (min-height: 680px)').matches;

  const en = basisLang === 'en';
  const WF = L(
    [
      'ninguna',
      'una',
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
    ],
    [
      'no',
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
    ],
  );
  const say = (n, g = 'f', bare = false) => {
    if (n < 0 || n > 20) return R.num(n);
    if (en) return n === 0 && bare ? 'none' : WF[n];
    if (g === 'm' && n === 0) return bare ? 'ninguno' : 'ningún';
    if (g === 'm' && n === 1) return bare ? 'uno' : 'un';
    return WF[n];
  };
  const many = (n, g, one, more) => `${say(n, g)} ${R.pl(n, one, more)}`;
  const VERB = L(
    {
      verificada: ['se verifica', 'se verifican'],
      contradicha: ['se contradice', 'se contradicen'],
      no_evaluable: ['no se puede evaluar', 'no se pueden evaluar'],
    },
    {
      verificada: ['is verified', 'are verified'],
      contradicha: ['is contradicted', 'are contradicted'],
      no_evaluable: ['cannot be assessed', 'cannot be assessed'],
    },
  );
  const SEC = L(
    {
      rec: 'Recomendación',
      res: 'Diseño del estudio',
      afi: 'Afirmaciones',
      dat: 'Datos y código',
      gap: 'Lagunas de reporte',
      cor: 'Correcciones publicadas',
      q: 'Preguntas para los autores',
      fd: 'Fortalezas y debilidades',
      ret: 'Sospechas retiradas',
      inc: 'Incidencias',
    },
    {
      rec: 'Recommendation',
      res: 'Study design',
      afi: 'Claims',
      dat: 'Data and code',
      gap: 'Reporting gaps',
      cor: 'Published corrections',
      q: 'Questions for the authors',
      fd: 'Strengths and weaknesses',
      ret: 'Withdrawn suspicions',
      inc: 'Issues',
    },
  );
  const QS = DS.questions();

  const phrases = [],
    sents = [],
    paras = [];
  const ph = (sec, text, { focus = null, cls = 'neu', match = null } = {}) => {
    const f = { id: `f${phrases.length}`, sec, focus, match, text };
    phrases.push(f);
    return `<a class="ph ${cls}" href="#${f.id}" data-ph="${f.id}">${text}</a>`;
  };
  const line = (h) => sents.push(h) - 1;
  const para = (cls, ...xs) => paras.push({ cls, idx: xs });

  const n = p.claims.length,
    first = (f) => p.claims.find(f)?.id ?? null;
  const conf = CONF[p.confidence];
  para(
    'lead',
    line(
      `${ph('rec', esc(DS.rec), { cls: `rc r-${esc(p.recommendation)}` })}${L(`, con confianza ${conf.es.toLowerCase()}.`, `, with ${conf.en.toLowerCase()} confidence.`)}`,
    ),
  );
  const cl = [];
  if (n) {
    const kinds = R.VORDER.filter((v) => T[v]);
    const parts = kinds.map((v) => {
      const k = T[v],
        subj =
          k === n
            ? n === 1
              ? L('Su única afirmación', 'Its only claim')
              : L(
                  `Sus ${say(n)} afirmaciones`,
                  n === 2 ? 'Both of its claims' : `All ${say(n)} of its claims`,
                )
            : say(k);
      return ph('afi', `${subj} ${VERB[v][k === 1 ? 0 : 1]}`, {
        focus: first((c) => c.verdict === v),
        cls: V[v].cls,
        match: (c) => c.verdict === v,
      });
    });
    cl.push(
      line(
        kinds.length === 1
          ? `${parts[0]}.`
          : L(
              `De sus ${say(n)} afirmaciones, ${R.joined(parts)}.`,
              `Of its ${say(n)} claims, ${R.joined(parts)}.`,
            ),
      ),
    );
    const has = (key) => (c) => !!c.issue && R.issueOf(c) === key;
    const allOf = (one, two, more) => {
      if (n === 1) return one;
      if (n === 2) return two;
      return more;
    };
    const who = (k) =>
      k === n ? allOf(L('ella', 'it'), L('las dos', 'both'), L('todas', 'all of them')) : say(k);
    const kc = T.confirmed,
      ko = T.open,
      km = T.missing;
    const said = [];
    if (kc) {
      const subject =
        kc === n
          ? allOf(
              L('Tiene', 'It has'),
              L('Las dos tienen', 'Both have'),
              L('Todas tienen', 'All of them have'),
            )
          : `${R.cap(say(kc))} ${R.pl(kc, L('tiene', 'has'), L('tienen', 'have'))}`;
      const what = L(
        R.pl(kc, 'un problema confirmado', 'problemas confirmados'),
        R.pl(kc, 'a confirmed problem', 'confirmed problems'),
      );
      said.push(
        `${subject} ${ph('afi', what, { focus: first(has('confirmed')), cls: 'pen', match: has('confirmed') })}`,
      );
    }
    const within = (k, key, es, english) => {
      const lead = !said.length;
      const link = ph('afi', L(es, lead ? R.cap(english) : english), {
        focus: first(has(key)),
        match: has(key),
      });
      said.push(L(`${lead ? 'En' : 'en'} ${who(k)} ${link}`, `${link} in ${who(k)}`));
    };
    if (ko)
      within(
        ko,
        'open',
        R.pl(ko, 'queda una duda sin confirmar', 'quedan dudas sin confirmar'),
        R.pl(ko, 'an unconfirmed doubt remains', 'unconfirmed doubts remain'),
      );
    if (km) within(km, 'missing', 'falta información', 'information is missing');
    cl.push(
      line(
        said.length
          ? `${R.joined(said)}.`
          : n === 1
            ? L('No deja problemas ni dudas.', 'It leaves no problems or doubts.')
            : L('Ninguna deja problemas ni dudas.', 'None of them leaves problems or doubts.'),
      ),
    );
    if (p.withdrawn)
      cl.push(
        line(
          L(
            `Antes de cerrar el dictamen, basis retiró ${ph('ret', `${say(p.withdrawn)} ${R.pl(p.withdrawn, 'sospecha que no resistió', 'sospechas que no resistieron')} la comprobación`)}.`,
            `Before finalizing the assessment, basis withdrew ${ph('ret', `${say(p.withdrawn)} ${R.pl(p.withdrawn, 'suspicion that did not survive', 'suspicions that did not survive')} checking`)}.`,
          ),
        ),
      );
  } else
    cl.push(
      line(L('No hubo afirmaciones que basis pudiera comprobar.', 'There were no claims basis could check.')),
    );
  para('', ...cl);

  const dc = p.data.length,
    st = p.stats.length,
    nc = p.not_checkable.length;
  const fail = T.data.discrepancia,
    unsure = T.data.dudosa,
    gone = T.data.descartada,
    noex = T.data.no_ejecutable,
    sbad = T.stats.incoherente,
    sunsure = T.stats.dudosa,
    sgone = T.stats.descartada;
  const ev = [];
  if (dc || st) {
    const acts = [];
    if (dc)
      acts.push(
        ph(
          'dat',
          L(
            `rehízo ${many(dc, 'm', 'cálculo', 'cálculos')}`,
            `reran ${many(dc, 'm', 'calculation', 'calculations')}`,
          ),
          { focus: 'cal' },
        ),
      );
    if (st)
      acts.push(
        ph(
          'dat',
          L(
            `revisó ${many(st, 'f', 'estadística publicada', 'estadísticas publicadas')}`,
            `checked ${many(st, 'f', 'published statistic', 'published statistics')}`,
          ),
          { focus: 'est' },
        ),
      );
    const bad = [];
    if (fail)
      bad.push(
        ph(
          'dat',
          `${say(fail, 'm')} ${L(R.pl(fail, 'cálculo no coincide', 'cálculos no coinciden'), R.pl(fail, 'calculation does not match', 'calculations do not match'))}`,
          { focus: 'cal', cls: 'pen' },
        ),
      );
    if (unsure)
      bad.push(
        ph(
          'dat',
          `${say(unsure, 'm')} ${L(R.pl(unsure, 'cálculo tiene una discrepancia sin confirmar', 'cálculos tienen discrepancias sin confirmar'), R.pl(unsure, 'calculation has an unconfirmed mismatch', 'calculations have unconfirmed mismatches'))}`,
          { focus: 'cal' },
        ),
      );
    if (gone)
      bad.push(
        ph(
          'dat',
          `${say(gone, 'm')} ${L(R.pl(gone, 'cálculo tiene una discrepancia descartada', 'cálculos tienen discrepancias descartadas'), R.pl(gone, 'calculation has a dismissed mismatch', 'calculations have dismissed mismatches'))}`,
          { focus: 'cal' },
        ),
      );
    if (noex)
      bad.push(
        ph(
          'dat',
          `${say(noex, 'm')} ${L(R.pl(noex, 'cálculo no se pudo ejecutar', 'cálculos no se pudieron ejecutar'), R.pl(noex, 'calculation could not run', 'calculations could not run'))}`,
          { focus: 'cal' },
        ),
      );
    if (sbad)
      bad.push(
        ph(
          'dat',
          `${say(sbad)} ${L(R.pl(sbad, 'estadística no es coherente', 'estadísticas no son coherentes'), R.pl(sbad, 'statistic is inconsistent', 'statistics are inconsistent'))}`,
          { focus: 'est', cls: 'pen' },
        ),
      );
    if (sunsure)
      bad.push(
        ph(
          'dat',
          `${say(sunsure)} ${L(R.pl(sunsure, 'estadística tiene una incoherencia sin confirmar', 'estadísticas tienen incoherencias sin confirmar'), R.pl(sunsure, 'statistic has an unconfirmed inconsistency', 'statistics have unconfirmed inconsistencies'))}`,
          { focus: 'est' },
        ),
      );
    if (sgone)
      bad.push(
        ph(
          'dat',
          `${say(sgone)} ${L(R.pl(sgone, 'estadística tiene una incoherencia descartada', 'estadísticas tienen incoherencias descartadas'), R.pl(sgone, 'statistic has a dismissed inconsistency', 'statistics have dismissed inconsistencies'))}`,
          { focus: 'est' },
        ),
      );
    const ok = T.data.verificado + T.stats.coherente;
    const out = bad.length
      ? `${R.joined(bad)}${ok ? L('; el resto coincide', '; the rest match') : ''}`
      : L('todo coincide', 'everything matches');
    ev.push(
      line(
        `${dc ? L('Con los datos de la carpeta, basis', 'Using the data in the folder, basis') : L('En el texto, basis', 'In the text, basis')} ${R.joined(acts)}: ${out}.`,
      ),
    );
  } else {
    const none = ph('dat', L('cifras que basis pudiera recalcular', 'figures basis could recompute'), {
      focus: 'cal',
    });
    ev.push(
      line(
        L(
          `No hubo ${none} con los datos de la carpeta.`,
          `There were no ${none} from the data in the folder.`,
        ),
      ),
    );
  }
  if (nc)
    ev.push(
      line(
        `${ph('dat', R.cap(L(many(nc, 'm', 'resultado', 'resultados'), many(nc, 'm', 'result', 'results'))), { focus: 'nc' })} ${L(`${R.pl(nc, 'queda', 'quedan')} sin comprobar`, `${R.pl(nc, 'remains', 'remain')} unchecked`)}.`,
      ),
    );
  const pr = T.gaps.problema,
    du = T.gaps.duda,
    mi = T.gaps.faltante;
  const has = [
    pr &&
      ph(
        'gap',
        L(many(pr, 'm', 'problema', 'problemas'), many(pr, 'm', 'problem', 'problems')),
        { focus: 'prob', cls: 'pen' },
      ),
    du &&
      ph(
        'gap',
        L(
          many(du, 'f', 'duda sin confirmar', 'dudas sin confirmar'),
          many(du, 'f', 'unconfirmed doubt', 'unconfirmed doubts'),
        ),
        { focus: 'duda' },
      ),
  ].filter(Boolean);
  const A = has.length ? `${L('El reporte tiene', 'The reporting has')} ${R.joined(has)}` : '';
  const B = mi
    ? ph(
        'gap',
        L(
          `información en ${many(mi, 'm', 'punto', 'puntos')}`,
          `information on ${many(mi, 'm', 'point', 'points')}`,
        ),
        { focus: 'miss' },
      )
    : '';
  ev.push(
    line(
      A && B
        ? L(`${A} y le falta ${B}.`, `${A}, and lacks ${B}.`)
        : A
          ? `${A}.`
          : B
            ? L(`Al reporte le falta ${B}.`, `The reporting lacks ${B}.`)
            : L('No hay lagunas de reporte que señalar.', 'There are no reporting gaps to flag.'),
    ),
  );
  if (p.corrections.length)
    ev.push(
      line(
        `${L('El análisis tiene en cuenta', 'The analysis accounts for')} ${ph('cor', L(many(p.corrections.length, 'f', 'corrección publicada', 'correcciones publicadas'), many(p.corrections.length, 'f', 'published correction', 'published corrections')))}.`,
      ),
    );
  para('', ...ev);

  const nq = QS.length,
    ns = p.strengths.length,
    nw = p.weaknesses.length;
  const qs = nq
    ? `${L(R.pl(nq, 'Queda', 'Quedan'), R.pl(nq, 'There is', 'There are'))} ${ph('q', L(many(nq, 'f', 'pregunta', 'preguntas'), many(nq, 'f', 'question', 'questions')))} ${L('para los autores', 'left for the authors')}`
    : L('No quedan preguntas para los autores', 'No questions are left for the authors');
  const fdp =
    ns || nw
      ? ph(
          'fd',
          R.joined(
            [
              ns && L(many(ns, 'f', 'fortaleza', 'fortalezas'), many(ns, 'f', 'strength', 'strengths')),
              nw && L(many(nw, 'f', 'debilidad', 'debilidades'), many(nw, 'f', 'weakness', 'weaknesses')),
            ].filter(Boolean),
          ),
        )
      : '';
  const ni = p.errors.length + p.integrity.length;
  para(
    '',
    line(fdp ? `${qs}${L(', y basis anota ', ', and basis notes ')}${fdp}.` : `${qs}.`),
    ...(ni
      ? [
          line(
            L(
              `La revisión anotó ${ph('inc', many(ni, 'f', 'incidencia', 'incidencias'))}.`,
              `The review logged ${ph('inc', many(ni, 'f', 'issue', 'issues'))}.`,
            ),
          ),
        ]
      : []),
  );

  const design = p.design ? ph('res', L('Diseño del estudio', 'Study design')) : '';
  DS.head($('#head'), { rec: false });
  const words = p.summary.trim().split(/\s+/).length;
  $('#sum-h').innerHTML = L(
    `Resumen<small>${words} palabras</small>`,
    `Summary<small>${words} words</small>`,
  );
  $('#sumt').textContent = p.summary;
  $('#design').outerHTML = design ? `<p class="design">${design}</p>` : '';
  $('#paras').innerHTML = paras
    .map((x) => `<p class="${x.cls}">${x.idx.map((i) => sents[i]).join(' ')}</p>`)
    .join('');

  $('#pages-h').textContent = !DS.pages.length
    ? L(
        'Las páginas del PDF no están guardadas en esta revisión.',
        'The PDF pages are not saved in this review.',
      )
    : DS.pages.length === 1
      ? L('Página citada', 'Cited page')
      : L(`${DS.pages.length} páginas citadas`, `${DS.pages.length} cited pages`);
  $('#shelf').innerHTML = DS.pages
    .map((pg, i) => {
      const marks = pg.marks.map((m) => ({
        q: m.q,
        cls: m.kind === 'afirmacion' ? V[m.claim.verdict].cls : ROLE[m.kind]?.cls || 'v-pend',
      }));
      return `<button type="button" data-at="${i}" aria-label="${esc(R.fileLabel(pg.file))}, ${L('página', 'page')} ${pg.page}">${R.sheet(pg.img, marks)}<span><b>${pg.file === R.mainFile ? `p. ${pg.page}` : `${esc(R.fileLabel(pg.file))}, p. ${pg.page}`}</b></span></button>`;
    })
    .join('');
  $$('#shelf [data-at]').forEach((b) => b.addEventListener('click', () => DS.openAt(+b.dataset.at)));

  const panel = $('#panel'),
    rest = $('#rest');
  const claimRow = (
    c,
    open,
  ) => `<div class="cl"><button class="cl-row ${V[c.verdict].cls}" type="button" aria-expanded="${open}" data-c="${esc(c.id)}"><b>${esc(c.id)}</b><span class="st"><span class="u">${esc(c.statement)}</span></span></button>
    <div class="cl-d"${open ? '' : ' hidden'}>
      <div class="cl-t">
        <p class="recline">${DS.vword(c.verdict)}${DS.conf(c.confidence)}</p>
        ${c.confidence_reason ? `<p class="serif" style="font-size:14.5px;color:var(--ink-3)">${esc(c.confidence_reason)}</p>` : ''}
        <p class="serif">${DS.named(c.rationale)}</p>
        ${DS.alternatives(c)}
        ${DS.issue(c)}
        ${DS.recalcs(c)}
      </div>
      <div class="cl-f">
        ${DS.fig(c.quote)}
        ${
          DS.evidence(c).length
            ? `<div class="ev">${DS.evidence(c)
                .map(
                  (g) =>
                    `<div class="ev-g ${g.cls}"><p class="lbl">${g.label} · ${g.items.length}</p>${g.items.map((e) => DS.fig(e)).join('')}</div>`,
                )
                .join('')}</div>`
            : ''
        }
      </div>
    </div></div>`;

  function body(f) {
    switch (f.sec) {
      case 'rec':
        return `<p class="scale">${REC.map((r) => `<span class="${r.key === p.recommendation ? `hl on r-${r.key}` : ''}">${L(r.es, r.en)}</span>`).join('<span aria-hidden="true">·</span>')}</p>
          <p class="recline">${DS.conf(p.confidence)}</p><p class="serif">${DS.named(p.rationale)}</p>
          ${p.basis.length ? `<div class="grp"><p class="lbl">${L('Lo que decide la recomendación', 'What decides the recommendation')}</p><ul>${DS.decisive()}</ul></div>` : ''}`;
      case 'res':
        return `<p class="lbl">${esc(p.field)}</p><p class="serif">${DS.named(p.design)}</p>`;
      case 'afi': {
        const xs = f.match ? p.claims.filter(f.match) : p.claims;
        return `<p class="serif">${R.cap(f.text.replace(/<[^>]+>/g, ''))}.</p><div class="grp">${xs.map((c) => claimRow(c, c.id === f.focus)).join('')}</div>`;
      }
      case 'dat':
        return `${p.data.length ? `<div class="grp" data-g="cal"><p class="lbl">${L('Cálculos con los datos de la carpeta', 'Calculations with the folder data')}</p><ul>${DS.data()}</ul></div>` : ''}
          ${p.stats.length ? `<div class="grp" data-g="est"><p class="lbl">${L('Estadísticas publicadas', 'Published statistics')}</p><ul>${DS.stats()}</ul></div>` : ''}
          ${p.not_checkable.length ? `<div class="grp" data-g="nc"><p class="lbl">${L('No se pudo comprobar', 'Could not be checked')}</p><ul>${DS.unchecked()}</ul></div>` : ''}
          ${p.resources.length ? `<div class="grp"><p class="lbl">${L('Recursos que usa el artículo', 'Resources the paper uses')}</p><ul class="fdl few v-pend">${DS.resources()}</ul></div>` : ''}
          ${p.cited.length ? `<div class="grp"><p class="lbl">${L('Lo que basis buscó de lo que cita el artículo', 'What basis looked for among what the paper cites')}</p><ul>${DS.cited()}</ul></div>` : ''}`;
      case 'gap':
        return `<div class="grp"><ul>${DS.gaps()}</ul></div>`;
      case 'ret':
        return `<div class="grp"><ul>${DS.withdrawn()}</ul></div>`;
      case 'inc':
        return DS.issues();
      case 'cor':
        return `<div class="grp"><ul>${DS.corrections()}</ul></div>`;
      case 'q':
        return `<div class="grp"><ol class="qs">${QS.map(({ q, ids }) => `<li><p class="serif">${esc(q)}</p>${ids.length ? `<p class="qm">${L('Sobre', 'On')} ${esc(ids.join(' · '))}</p>` : ''}</li>`).join('')}</ol></div>`;
      case 'fd':
        return `<div class="pair"><div class="grp v-verificada"><p class="lbl">${L('Fortalezas', 'Strengths')}</p><ul class="fdl">${p.strengths.map((s) => `<li class="serif">${DS.named(s)}</li>`).join('')}</ul></div>
          <div class="grp v-no_evaluable"><p class="lbl">${L('Debilidades', 'Weaknesses')}</p><ul class="fdl">${p.weaknesses.map((s) => `<li class="serif">${DS.named(s)}</li>`).join('')}</ul></div></div>`;
    }
    return '';
  }
  const count = (f) =>
    ({
      afi: f.match ? p.claims.filter(f.match).length : n,
      dat: dc + st,
      gap: DS.gapList.length,
      cor: p.corrections.length,
      ret: p.dismissed.length,
      inc: ni,
      q: nq,
      fd: ns + nw,
    })[f.sec] || '';

  let open = null;
  function show(id) {
    $$('.ph.on').forEach((a) => a.classList.remove('on'));
    const f = phrases.find((x) => x.id === id);
    open = f ? f.id : null;
    if (!f) {
      panel.hidden = true;
      rest.hidden = false;
      history.replaceState(null, '', location.pathname);
      return;
    }
    const a = $(`.ph[data-ph="${f.id}"]`);
    a.classList.add('on');
    const c = count(f);
    panel.innerHTML = `<div class="p-top"><h2 tabindex="-1">${SEC[f.sec]}${c ? `<small>${c}</small>` : ''}</h2><button class="x" type="button" aria-label="${L('Cerrar', 'Close')}">${R.icon('cerrar')}</button></div><div class="p-body">${body(f)}</div>`;
    rest.hidden = true;
    panel.hidden = false;
    panel.style.animation = 'none';
    panel.offsetWidth;
    panel.style.animation = '';
    $('.x', panel).addEventListener('click', () => {
      const back = a;
      show(null);
      back.focus();
    });
    $$('.cl-row', panel).forEach((b) =>
      b.addEventListener('click', () => {
        const on = b.getAttribute('aria-expanded') !== 'true';
        $$('.cl-row', panel).forEach((o) => {
          o.setAttribute('aria-expanded', 'false');
          o.nextElementSibling.hidden = true;
        });
        b.setAttribute('aria-expanded', String(on));
        b.nextElementSibling.hidden = !on;
        if (on) b.scrollIntoView({ block: 'nearest', behavior: calm ? 'auto' : 'smooth' });
      }),
    );
    const g =
      f.focus && f.sec !== 'afi'
        ? $(`[data-g="${f.focus}"]`, panel)
        : f.sec === 'afi'
          ? $('.cl-row[aria-expanded="true"]', panel)
          : null;
    if (g && g !== $('.grp', panel))
      requestAnimationFrame(() => {
        g.scrollIntoView({ block: 'start', behavior: calm ? 'auto' : 'smooth' });
        g.classList.add('flash');
      });
    if (!fixed()) panel.scrollIntoView({ block: 'start', behavior: calm ? 'auto' : 'smooth' });
    history.replaceState(null, '', `#${f.id}`);
  }
  document.addEventListener('click', (e) => {
    const a = e.target.closest('.ph');
    if (!a) return;
    e.preventDefault();
    show(open === a.dataset.ph ? null : a.dataset.ph);
  });
  addEventListener('keydown', (e) => {
    if (e.key !== 'Escape' || !open || document.querySelector(':popover-open, dialog[open]')) return;
    const a = $(`.ph[data-ph="${open}"]`);
    show(null);
    a?.focus();
  });

  const read = $('#read');
  function fit() {
    read.style.removeProperty('--fs');
    if (!fixed()) return;
    let fs = 19;
    read.style.setProperty('--fs', `${fs}px`);
    while (fs > 14 && read.scrollHeight > read.clientHeight + 1) {
      fs -= 0.25;
      read.style.setProperty('--fs', `${fs}px`);
    }
  }
  let wait = 0;
  new ResizeObserver(() => {
    clearTimeout(wait);
    wait = setTimeout(fit, 60);
  }).observe(document.body);
  document.fonts?.ready.then(fit);
  fit();

  const start = location.hash.slice(1);
  if (phrases.some((f) => f.id === start)) show(start);
})();
