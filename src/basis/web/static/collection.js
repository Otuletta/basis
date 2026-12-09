(() => {
  const B = window.BASIS_COLECCION,
    C = window.BASIS_CITAS || {};
  const $ = (s, r = document) => r.querySelector(s),
    $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fixed = () =>
    !document.documentElement.classList.contains('long') &&
    matchMedia('(min-width: 1100px) and (min-height: 680px)').matches;
  const esc = (s) =>
    String(s ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
  const split = (s) => {
    const m = String(s).match(/^(.*?)\s*\((.*)\)$/);
    return m ? [m[1], m[2]] : [s, ''];
  };
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  const secs = (x) => {
    x = Math.round(x);
    return x < 60 ? `${x} s` : `${Math.floor(x / 60)} min${x % 60 ? ` ${x % 60} s` : ''}`;
  };
  const usd = (x) =>
    `${x.toLocaleString(basisLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 })} USD`;
  const ICON = {
    folder:
      '<path d="M3.5 7.5a2 2 0 0 1 2-2h3.8l1.8 2.2h7.4a2 2 0 0 1 2 2v7.8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/>',
    lines: '<path d="M5 7h14M5 12h14M5 17h9"/>',
    how: '<rect x="7" y="7" width="10" height="10" rx="2.2"/><path d="M10 4v3M14 4v3M10 17v3M14 17v3M4 10h3M4 14h3M17 10h3M17 14h3"/>',
    tension: '<path d="M3.5 12h6M7 9l3 3-3 3M20.5 12h-6M17 9l-3 3 3 3"/>',
    shared: '<circle cx="9.2" cy="12" r="5.2"/><circle cx="14.8" cy="12" r="5.2"/>',
    arrow: '<path d="M7 17 17 7M8.5 7H17v8.5"/>',
    close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    data: '<rect x="4" y="5" width="16" height="14" rx="2.6"/><path d="M4 10h16M9.5 10v9"/>',
    missing: '<circle cx="12" cy="12" r="8" stroke-dasharray="2.6 2.8"/><path d="M12 8.6v6.8M8.6 12h6.8"/>',
    issue: '<path d="M12 4.2 20.6 19H3.4z"/><path d="M12 10v4"/><circle cx="12" cy="16.6" r=".4" fill="currentColor"/>',
    down: '<path d="M7 10l5 5 5-5"/>',
  };
  const icon = (k) => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${ICON[k]}</svg>`;
  const base = `/revision/${encodeURIComponent(B.revision)}`;
  const dossierOf = (art) => `${base}/${encodeURIComponent(art.codigo)}/dossier`;
  const paperOf = (art) => `${base}/${encodeURIComponent(art.codigo)}`;
  const plain = (s) =>
    String(s || '')
      .toLowerCase()
      .replace(/^\d+[_\s-]*/, '')
      .replace(/[_\s]+/g, ' ')
      .trim();
  const obsLabel = (o) =>
    o.missing
      ? L('Información faltante', 'Missing information')
      : o.confirmed
        ? L('Problema confirmado', 'Confirmed problem')
        : L('Duda sin confirmar', 'Unconfirmed doubt');

  const arts = B.articulos,
    col = B.coleccion;
  const VCLS = { verificada: 'v-verificada', no_evaluable: 'v-no_evaluable', contradicha: 'v-contradicha' };
  const PLURAL = { verificada: 'Verificadas', no_evaluable: 'No evaluables', contradicha: 'Contradichas' };
  const CONF = { alta: 3, media: 2, baja: 1 };
  const CONF_EN = { alta: 'high', media: 'medium', baja: 'low' };
  const confLabel = (c) => L(`confianza ${c}`, `${CONF_EN[c] || c} confidence`);
  const recName = (art) => {
    const [es, en] = split(B.etiquetas.recomendacion[art.recomendacion] || art.recomendacion_label);
    return L(es, en || es);
  };
  const quoted = (s) => L(`«${s}»`, `“${s}”`);
  const abiertos = (art) => art.afirmaciones.reduce((n, a) => n + a.abiertos, 0);
  const pips = (c) =>
    `<span class="pips" aria-hidden="true">${[1, 2, 3].map((k) => `<i${k <= CONF[c] ? ' class="on"' : ''}></i>`).join('')}</span>`;
  const mkCls = (a) =>
    `mk ${VCLS[a.veredicto]} c-${a.confianza}${a.abiertos ? (a.hallazgos.mayor ? ' m' : ' o') : ''}`;
  const sample = (v, c, d = '') => `<i class="mk ${VCLS[v]} c-${c}${d}"></i>`;
  const state = { sel: null, filter: null, order: 'numero', par: null };

  $('#q-res').innerHTML = `${icon('lines')}<span>${L('Resumen', 'Summary')}</span>`;
  $('#q-hecho').innerHTML = `${icon('how')}<span>${L('Cómo se hizo', 'How it was made')}</span>`;
  $('#q-res').setAttribute('aria-label', L('Resumen de la colección', 'Collection summary'));
  $('#q-hecho').setAttribute('aria-label', L('Cómo se hizo la revisión', 'How the review was made'));
  const lost = arts.filter((a) => a.fallido).length;
  $('#ctx').innerHTML = [
    `<b>${plural(arts.length, L('artículo', 'paper'), L('artículos', 'papers'))}</b>`,
    `<b>${plural(col.afirmaciones, L('afirmación', 'claim'), L('afirmaciones', 'claims'))}</b>`,
    lost ? L(`${lost} sin revisar`, `${lost} not reviewed`) : '',
  ]
    .filter(Boolean)
    .map((x) => `<span>${x}</span>`)
    .join('');
  $('#run').textContent =
    basisRun(col.segundos, col.coste, col.hecho, secs, usd);
  $('#resumen').textContent = col.resumen;
  $('#resumen').hidden = !col.resumen;
  $('#faltan').innerHTML = [
    col.falta.length
      ? `<div>${icon('missing')}<dt>${L('Evidencia que falta', 'Missing evidence')}</dt><dd><ul>${col.falta.map((x) => `<li>${esc(cap(x.trim()))}</li>`).join('')}</ul></dd></div>`
      : '',
    col.errores.length
      ? `<div>${icon('issue')}<dt>${L('Incidencias', 'Issues')}</dt><dd>${col.errores.map(esc).join(' ')}</dd></div>`
      : '',
  ].join('');
  $('#q-res').hidden = !col.resumen && !$('#faltan').innerHTML;
  $('#pop-hecho').innerHTML = basisHecho(col.hecho);

  $('#counts').innerHTML = ['verificada', 'no_evaluable', 'contradicha']
    .map((v, i) => {
      const n = arts.reduce((s, art) => s + art.afirmaciones.filter((a) => a.veredicto === v).length, 0);
      const [name, en] = split(B.etiquetas.veredicto[v]);
      return `<button class="count ${VCLS[v]}${n ? '' : ' zero'}" type="button" data-v="${v}" aria-pressed="false" style="--i:${i}"><b>${n}</b><span><span class="hl">${L(n === 1 ? name : PLURAL[v], name)}</span>${en ? `<small>(${esc(en)})</small>` : ''}</span></button>`;
    })
    .join('');

  const notes = [
    ...B.conflictos.map((c) => ({
      kind: 'tension',
      label: L('Tensión', 'Tension'),
      arts: [...c.articulos].sort(),
      html: `${esc(c.texto)}${c.afirmaciones.length ? ` <b>${L(c.afirmaciones.length === 1 ? 'Afirmación' : 'Afirmaciones', c.afirmaciones.length === 1 ? 'Claim' : 'Claims')} ${esc(c.afirmaciones.join(', '))}.</b>` : ''}`,
    })),
    ...B.compartidos.map((c) => ({
      kind: 'shared',
      label: L('Recurso compartido', 'Shared resource'),
      arts: [...c.articulos].sort(),
      html: `<b>${esc(c.recurso.replace(/[.\s]+$/, ''))}.</b> ${esc(c.nota)}${c.base === 'lectura_del_modelo' ? L(' Lo infiere el modelo al leer los dossiers.', ' Inferred by the model from the dossiers.') : ''}`,
    })),
  ].map((x, i) => ({ ...x, n: i + 1 }));
  const nameOf = (code) => arts.find((a) => a.codigo === code).corto;
  $('#notes').innerHTML = notes
    .map(
      (x, i) =>
        `<li><button class="note" type="button" id="n${x.n}" data-n="${x.n}" aria-expanded="false" style="--i:${i + 1}"><b>${x.n}</b><span><span class="nk">${icon(x.kind)}<span>${x.label}</span><span>${x.arts.map((code) => esc(nameOf(code))).join(' · ')}</span></span><span class="nt clip">${x.html}</span></span></button></li>`,
    )
    .join('');
  $('.cruces').hidden = !notes.length;

  const grid = $('#grid');
  const snug = () => {
    grid.classList.remove('tight');
    if (fixed()) grid.classList.toggle('tight', grid.scrollHeight > grid.clientHeight + 1);
  };
  grid.style.setProperty('--rows', Math.ceil((arts.length + 1) / 2));
  document.documentElement.classList.toggle('long', arts.length > 7);
  const entries = arts.map((art, i) => {
    const rec = recName(art);
    const fns = notes
      .filter((x) => x.arts.includes(art.codigo))
      .map(
        (x) =>
          `<a class="fn" href="#n${x.n}" data-n="${x.n}" aria-label="${L('Nota', 'Note')} ${x.n}: ${x.label}">${x.n}</a>`,
      )
      .join('');
    const marks = art.afirmaciones
      .map(
        (a, k) =>
          `<button class="${mkCls(a)}" type="button" data-af="${esc(`${art.codigo}-${a.id}`)}" data-v="${esc(a.veredicto)}" style="--k:${k}" aria-label="${esc(a.id)}: ${esc(B.etiquetas.veredicto[a.veredicto])}, ${confLabel(a.confianza)}. ${esc(a.texto)}"></button>`,
      )
      .join('');
    const el = document.createElement('article');
    el.className = 'entry';
    el.dataset.art = art.codigo;
    el.style.setProperty('--i', i);
    el.innerHTML = `<p class="top"><span class="no">${esc(art.codigo)}</span><span class="tema">${esc(art.tema)}</span></p>
      <h3 class="nm"><button class="open" type="button" aria-expanded="false" aria-controls="ficha">${esc(art.corto)}</button>${fns ? `<span class="fns">${fns}</span>` : ''}</h3>
      ${art.fallido || plain(art.titulo) !== plain(art.corto) ? `<p class="tit">${esc(art.fallido ? art.errores.join(' ') : art.titulo)}</p>` : ''}
      ${art.fallido ? `<p class="rec"><span class="rl">${L('No se pudo revisar', 'Could not be reviewed')}</span></p>` : `<p class="rec r-${esc(art.recomendacion)}"><span class="rl">${esc(rec)}</span><span class="cf">${pips(art.confianza)}${confLabel(art.confianza)}</span></p>`}
      <div class="marks" role="group" aria-label="${L('Afirmaciones de', 'Claims in')} ${esc(art.corto)}">${marks}</div>
      <a class="go" href="${art.fallido ? paperOf(art) : dossierOf(art)}" tabindex="-1" aria-label="${art.fallido ? L(`Ver el artículo de ${esc(art.corto)}`, `View the ${esc(art.corto)} paper`) : L(`Abrir el dossier de ${esc(art.corto)}`, `Open the ${esc(art.corto)} dossier`)}">${icon('arrow')}</a>`;
    return { art, el };
  });
  const legend = document.createElement('ul');
  legend.className = 'legend';
  legend.setAttribute('aria-label', L('Cómo leer las marcas', 'How to read the marks'));
  legend.innerHTML = [
    [
      sample('verificada', 'media') + sample('no_evaluable', 'media') + sample('contradicha', 'media'),
      L(
        'Cada marca es una afirmación. El color dice si se sostiene, no se puede saber o se contradice.',
        'Each mark is a claim. The color says whether it holds, cannot be assessed or is contradicted.',
      ),
    ],
    [
      sample('verificada', 'alta') + sample('verificada', 'media') + sample('verificada', 'baja'),
      L(
        'El largo es la confianza: alta, media o baja.',
        'The length is the confidence: high, medium or low.',
      ),
    ],
    [
      sample('verificada', 'media', ' o') + sample('verificada', 'media', ' m'),
      L(
        'El punto rojo marca observaciones abiertas; relleno, un hallazgo mayor.',
        'A red dot marks open observations; filled in, a major finding.',
      ),
    ],
  ]
    .map(([s, t]) => `<li><span class="s">${s}</span><span>${t}</span></li>`)
    .join('');
  const entry = (code) => entries.find((e) => e.art.codigo === code);

  const ORDER = {
    numero: (a, b) => a.art.codigo.localeCompare(b.art.codigo),
    confianza: (a, b) =>
      CONF[b.art.confianza] - CONF[a.art.confianza] || a.art.codigo.localeCompare(b.art.codigo),
    dudas: (a, b) => abiertos(b.art) - abiertos(a.art) || a.art.codigo.localeCompare(b.art.codigo),
  };
  const place = () => {
    grid.replaceChildren(...[...entries].sort(ORDER[state.order]).map((e) => e.el), legend);
    snug();
  };
  function sortBy(key) {
    if (key === state.order) return;
    state.order = key;
    $$('.rail button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.o === key)));
    const before = new Map(entries.map((e) => [e, e.el.getBoundingClientRect()]));
    place();
    if (calm) return;
    entries.forEach((e) => {
      const a = before.get(e),
        b = e.el.getBoundingClientRect(),
        dx = a.left - b.left,
        dy = a.top - b.top;
      if (dx || dy)
        e.el.animate([{ translate: `${dx}px ${dy}px` }, { translate: '0 0' }], {
          duration: 600,
          easing: 'cubic-bezier(0.22, 1.2, 0.36, 1)',
        });
    });
  }
  $$('.rail button').forEach((b) => b.addEventListener('click', () => sortBy(b.dataset.o)));
  place();

  const rays = [];
  arts.forEach((art) => {
    const groups = Object.fromEntries(art.afirmaciones.map((a) => [a.id, []])),
      rest = [];
    (C[art.codigo] || []).forEach((c) => {
      const d = c.de.find((x) => groups[x]);
      d ? groups[d].push(c) : rest.push(c);
    });
    art.afirmaciones.forEach((a) => groups[a.id].forEach((c) => rays.push({ art, a, c })));
    rest.forEach((c) => rays.push({ art, a: null, c }));
  });
  const svg = $('#rays'),
    ring = $('#ring'),
    LEN = { alta: 28, media: 21, baja: 14 },
    RI = 86,
    GAP = 4;
  {
    const step = (360 - GAP * arts.length) / rays.length;
    let ang = -90 + GAP / 2,
      prev = null,
      s = '<circle class="dots" cx="120" cy="120" r="76"/>';
    rays.forEach((r, n) => {
      if (prev && prev !== r.art) ang += GAP;
      prev = r.art;
      r.ang = ang + step / 2;
      r.ro = RI + (r.a ? LEN[r.a.confianza] : 8);
      const t = (r.ang * Math.PI) / 180,
        cx = Math.cos(t),
        cy = Math.sin(t);
      s += `<line class="ray ${r.a ? VCLS[r.a.veredicto] : 'v-x'}" style="--n:${n}" x1="${(120 + RI * cx).toFixed(2)}" y1="${(120 + RI * cy).toFixed(2)}" x2="${(120 + r.ro * cx).toFixed(2)}" y2="${(120 + r.ro * cy).toFixed(2)}"/>`;
      ang += step;
    });
    svg.innerHTML = s;
    rays.forEach((r, n) => {
      r.el = svg.children[n + 1];
    });
  }
  ring.setAttribute(
    'aria-label',
    L(
      `${rays.length} citas literales. Usa las flechas para recorrerlas.`,
      `${plural(rays.length, 'verbatim quote', 'verbatim quotes')}. Use the arrow keys to go through them.`,
    ),
  );
  ring.closest('.dial').hidden = !rays.length;
  const num = $('#num');
  num.textContent = rays.length;
  if (!calm && rays.length) {
    const t0 = performance.now() + 250,
      dur = 1000;
    const tick = (t) => {
      const p = Math.min(1, Math.max(0, (t - t0) / dur));
      num.textContent = Math.round(rays.length * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(tick);
    };
    num.textContent = 0;
    requestAnimationFrame(tick);
  }

  const peek = $('#peek');
  function showPeek(html, r, where = 'up') {
    peek.innerHTML = html;
    peek.classList.add('on');
    const w = peek.offsetWidth,
      h = peek.offsetHeight,
      m = 12;
    let x, y;
    if (where === 'left' && r.left - w - m > 8) {
      x = r.left - w - m;
      y = (r.top + r.bottom) / 2 - h / 2;
    } else {
      x = (r.left + r.right) / 2 - w / 2;
      y = r.top - h - m;
      if (y < 8) y = r.bottom + m;
    }
    peek.style.translate = `${Math.round(Math.max(8, Math.min(innerWidth - w - 8, x)))}px ${Math.round(Math.max(8, Math.min(innerHeight - h - 8, y)))}px`;
  }
  const hidePeek = () => peek.classList.remove('on');
  function peekClaim(art, a, el, where) {
    const [es, en] = split(B.etiquetas.veredicto[a.veredicto]),
      n = a.abiertos;
    showPeek(
      `<p class="ph"><span>${esc(art.codigo)} · ${esc(art.corto)} · ${esc(a.id)}</span><span class="chip ${VCLS[a.veredicto]}">${es}${en ? ` <small>(${en})</small>` : ''}</span></p>
      <p class="pt">${esc(a.texto)}</p>
      <p class="pm">${cap(confLabel(a.confianza))} · ${plural(a.citas, L('cita', 'quote'), L('citas', 'quotes'))}${n ? ` · ${plural(n, L('observación', 'observation'), L('observaciones', 'observations'))}` : ''}${a.hallazgos.mayor ? L(' · hallazgo mayor', ' · major finding') : ''}</p>
      ${a.duda ? `<p class="pd"><b>${obsLabel(a.observacion)}</b>${esc(a.duda)}</p>` : ''}`,
      el.getBoundingClientRect(),
      where,
    );
  }
  addEventListener('scroll', hidePeek, { passive: true, capture: true });

  let live = -1;
  function lightRay(n) {
    if (n === live) return;
    if (live >= 0) rays[live].el.classList.remove('on');
    live = n;
    if (n < 0) {
      hidePeek();
      return;
    }
    const r = rays[n],
      box = svg.getBoundingClientRect(),
      k = box.width / 240,
      t = (r.ang * Math.PI) / 180;
    r.el.classList.add('on');
    const x = box.left + (120 + (r.ro + 4) * Math.cos(t)) * k,
      y = box.top + (120 + (r.ro + 4) * Math.sin(t)) * k;
    showPeek(
      `<p class="ph"><span>${esc(r.art.codigo)} · ${esc(r.art.corto)} · ${r.a ? esc(r.a.id) : L('datos y método', 'data and methods')}</span></p><p class="pq">${quoted(esc(r.c.t))}</p><p class="pm">${esc(r.c.d)}</p>`,
      { left: x - 6, right: x + 6, top: y - 6, bottom: y + 6 },
      'left',
    );
  }
  ring.addEventListener('pointermove', (e) => {
    const box = svg.getBoundingClientRect(),
      k = 240 / box.width,
      x = (e.clientX - box.left) * k - 120,
      y = (e.clientY - box.top) * k - 120,
      d = Math.hypot(x, y);
    if (d < RI - 14 || d > 122) {
      lightRay(-1);
      return;
    }
    let ang = (Math.atan2(y, x) * 180) / Math.PI;
    if (ang < -90) ang += 360;
    let best = 0,
      dist = 999;
    rays.forEach((r, n) => {
      const q = Math.abs(r.ang - ang);
      if (q < dist) {
        dist = q;
        best = n;
      }
    });
    lightRay(best);
  });
  ring.addEventListener('pointerleave', () => lightRay(-1));
  ring.addEventListener('blur', () => lightRay(-1));
  ring.addEventListener('keydown', (e) => {
    const s = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!s || !rays.length) return;
    e.preventDefault();
    lightRay((Math.max(0, live) + (live < 0 ? 0 : s) + rays.length) % rays.length);
  });
  const fadeRays = (code) => {
    if (!state.filter) rays.forEach((r) => r.el.classList.toggle('faint', !!code && r.art.codigo !== code));
  };

  function filter(v) {
    state.filter = v;
    $$('.count').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === v)));
    $$('.marks .mk').forEach((m) => m.classList.toggle('off', !!v && m.dataset.v !== v));
    entries.forEach((e) =>
      e.el.classList.toggle('dim', !!v && !e.art.afirmaciones.some((a) => a.veredicto === v)),
    );
    rays.forEach((r) => r.el.classList.toggle('faint', !!v && (!r.a || r.a.veredicto !== v)));
  }
  $$('.count').forEach((b) =>
    b.addEventListener('click', () => filter(state.filter === b.dataset.v ? null : b.dataset.v)),
  );

  function linkNote(n, on) {
    const x = n && notes[n - 1];
    const show = on && x ? x : state.par && notes[state.par - 1];
    grid.classList.toggle('has-par', !!show);
    entries.forEach((e) => e.el.classList.toggle('linked', !!show && show.arts.includes(e.art.codigo)));
    $$('.note').forEach((b) => b.classList.toggle('on', !!show && b.dataset.n == show.n));
    $('#notes').classList.toggle('has-par', !!show);
    $$('.fn').forEach((f) => f.classList.toggle('on', !!show && f.dataset.n == show.n));
  }
  function pin(n) {
    state.par = state.par === n ? null : n;
    if (state.par && state.sel) choose(null);
    linkNote(null, false);
  }
  $$('.note').forEach((b) => {
    const n = +b.dataset.n;
    b.addEventListener('click', () => {
      const open = b.getAttribute('aria-expanded') !== 'true';
      b.setAttribute('aria-expanded', String(open));
      if (open !== (state.par === n)) pin(n);
    });
    b.addEventListener('pointerenter', () => linkNote(n, true));
    b.addEventListener('pointerleave', () => linkNote(null, false));
    b.addEventListener('focus', () => linkNote(n, true));
    b.addEventListener('blur', () => linkNote(null, false));
  });

  const ficha = $('#ficha'),
    rest = $('#rest');
  const extra = (art, d, tot) => {
    const rows = [];
    if (tot)
      rows.push(
        `<div>${icon('data')}<dt>${L('Datos de la carpeta', 'Data in the folder')}</dt><dd>${plural(tot, L('comprobación', 'check'), L('comprobaciones', 'checks'))}: ${basisChecks(d)}.</dd></div>`,
      );
    if (art.falta)
      rows.push(
        `<div>${icon('missing')}<dt>${L('Evidencia que falta', 'Missing evidence')}</dt><dd>${esc(cap(art.falta).replace(/\.*$/, '.'))}</dd></div>`,
      );
    if (art.incidencias.length)
      rows.push(
        `<div>${icon('issue')}<dt>${L('Incidencias', 'Issues')}</dt><dd>${art.incidencias.map(esc).join(' ')}</dd></div>`,
      );
    return rows.length ? `<dl class="extra">${rows.join('')}</dl>` : '';
  };
  function paint(art) {
    const d = art.datos,
      tot = d.ok + d.fallo + d.duda + d.descartada + d.no,
      rec = recName(art);
    ficha.innerHTML = `<div class="f-top"><span><b>${esc(art.codigo)}</b> · ${esc(art.corto)} · ${esc(art.tema)}</span><button class="x" type="button" aria-label="${L('Cerrar la ficha', 'Close the card')}">${icon('close')}</button></div>
      <div class="f-body">
        <h2 tabindex="-1">${esc(art.titulo)}</h2>
        ${art.fallido ? `<p class="rec"><span class="rl">${L('No se pudo revisar', 'Could not be reviewed')}</span></p>` : `<p class="rec r-${esc(art.recomendacion)}"><span class="rl">${esc(rec)}</span><span class="cf">${pips(art.confianza)}${confLabel(art.confianza)}</span></p>`}
        <div class="motivo"><p class="clip" id="motivo">${esc(art.fallido ? art.errores.join(' ') : art.motivo)}</p><button class="more" type="button" aria-expanded="false" aria-controls="motivo">${L('Ver más', 'Show more')}${icon('down')}</button></div>
        ${art.afirmaciones.length ? `<div><h3 class="lbl" style="margin-block-end:6px">${L('Afirmaciones', 'Claims')}</h3><ul class="lista">${art.afirmaciones.map((a) => `<li><button type="button" data-id="${esc(a.id)}"><i class="${mkCls(a)}"></i><b>${esc(a.id)}</b><span>${esc(a.texto)}</span></button></li>`).join('')}</ul></div>` : ''}
        ${extra(art, d, tot)}
      </div>
      ${art.fallido ? '' : `<a class="btn" href="${dossierOf(art)}">${L('Abrir dossier', 'Open dossier')}${icon('arrow')}</a>`}`;
    $('.x', ficha).addEventListener('click', () => {
      choose(null);
      $('.open', entry(art.codigo).el).focus();
    });
    const more = $('.more', ficha),
      mot = $('#motivo');
    more.addEventListener('click', () => {
      const all = mot.classList.toggle('all');
      more.setAttribute('aria-expanded', String(all));
      more.firstChild.textContent = all ? L('Ver menos', 'Show less') : L('Ver más', 'Show more');
    });
    $$('.lista button', ficha).forEach((b) => {
      const a = art.afirmaciones.find((x) => x.id === b.dataset.id),
        m = $(`.marks [data-af="${CSS.escape(`${art.codigo}-${a.id}`)}"]`);
      const on = () => {
          m.classList.add('live');
          peekClaim(art, a, b, 'left');
        },
        off = () => {
          m.classList.remove('live');
          hidePeek();
        };
      b.addEventListener('pointerenter', on);
      b.addEventListener('pointerleave', off);
      b.addEventListener('focus', on);
      b.addEventListener('blur', off);
    });
  }
  function choose(code) {
    state.sel = code;
    if (code && state.par) {
      state.par = null;
      linkNote(null, false);
    }
    grid.classList.toggle('has-sel', !!code);
    entries.forEach((e) => {
      const on = e.art.codigo === code;
      e.el.classList.toggle('sel', on);
      $('.open', e.el).setAttribute('aria-expanded', String(on));
      $('.go', e.el).tabIndex = on ? 0 : -1;
    });
    hidePeek();
    if (code) {
      paint(entry(code).art);
      rest.hidden = true;
      ficha.hidden = false;
      const mot = $('#motivo');
      $('.more', ficha).hidden = mot.scrollHeight <= mot.clientHeight + 2;
      if (!fixed()) ficha.scrollIntoView({ block: 'start', behavior: calm ? 'auto' : 'smooth' });
    } else {
      ficha.hidden = true;
      rest.hidden = false;
      fit();
    }
    history.replaceState(null, '', code ? `#${code}` : location.pathname + location.search);
  }

  entries.forEach(({ art, el }) => {
    $('.open', el).addEventListener('click', () => choose(state.sel === art.codigo ? null : art.codigo));
    el.addEventListener('pointerenter', () => fadeRays(art.codigo));
    el.addEventListener('pointerleave', () => fadeRays(null));
    $$('.marks .mk', el).forEach((m) => {
      const a = art.afirmaciones.find((x) => `${art.codigo}-${x.id}` === m.dataset.af);
      m.addEventListener('pointerenter', () => peekClaim(art, a, m));
      m.addEventListener('pointerleave', hidePeek);
      m.addEventListener('focus', () => peekClaim(art, a, m));
      m.addEventListener('blur', hidePeek);
      m.addEventListener('click', () => {
        if (state.sel !== art.codigo) choose(art.codigo);
      });
    });
    $$('.fn', el).forEach((f) => {
      const n = +f.dataset.n;
      f.addEventListener('pointerenter', () => linkNote(n, true));
      f.addEventListener('pointerleave', () => linkNote(null, false));
      f.addEventListener('click', (e) => {
        e.preventDefault();
        if (state.sel) choose(null);
        if (state.par !== n) pin(n);
        const b = $(`#n${n}`);
        b.setAttribute('aria-expanded', 'true');
        b.scrollIntoView({ block: 'nearest', behavior: calm ? 'auto' : 'smooth' });
      });
    });
  });

  function fit() {
    snug();
    const list = $('#notes');
    list.style.removeProperty('--lineas');
    if (!fixed() || rest.hidden) return;
    const set = (n) => list.style.setProperty('--lineas', n),
      fits = () => list.scrollHeight <= list.clientHeight + 1;
    let n = 2;
    set(n);
    if (!fits()) {
      list.style.overflow = 'auto';
      return;
    }
    list.style.overflow = '';
    while (n < 7 && (set(n + 1), fits())) n++;
    set(n);
  }

  addEventListener('keydown', (e) => {
    if (e.key !== 'Escape' || document.querySelector(':popover-open')) return;
    if (state.sel) {
      const c = state.sel;
      choose(null);
      $('.open', entry(c).el).focus();
    } else if (state.par) pin(state.par);
  });
  document.addEventListener('click', (e) => {
    if (state.sel && !e.target.closest('.entry, .ficha, .count, .rail, [popover], .bar')) choose(null);
  });

  let wait = 0;
  new ResizeObserver(() => {
    clearTimeout(wait);
    wait = setTimeout(fit, 60);
  }).observe(document.body);
  document.fonts?.ready.then(fit);
  const first = location.hash.slice(1);
  if (entry(first)) choose(first);
})();
