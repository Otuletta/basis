(() => {
  const B = window.BASIS_COLECCION,
    C = window.BASIS_CITAS || {};
  const $ = (s, r = document) => r.querySelector(s),
    $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fixed = () => matchMedia('(min-width: 1100px) and (min-height: 680px)').matches;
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
    `${x.toLocaleString(basisLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 })} USD`;
  const ICON = {
    file: '<path d="M7 3.5h6.5L18 8v11.5a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1v-15a1 1 0 0 1 1-1z"/><path d="M13 3.5V8.5h5"/>',
    lines: '<path d="M5 7h14M5 12h14M5 17h9"/>',
    how: '<rect x="7" y="7" width="10" height="10" rx="2.2"/><path d="M10 4v3M14 4v3M10 17v3M14 17v3M4 10h3M4 14h3M17 10h3M17 14h3"/>',
    arrow: '<path d="M7 17 17 7M8.5 7H17v8.5"/>',
    close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    down: '<path d="M7 10l5 5 5-5"/>',
  };
  const icon = (k) => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${ICON[k]}</svg>`;
  const base = `/revision/${encodeURIComponent(B.revision)}`;
  const obsLabel = (o) =>
    o.missing
      ? L('Información faltante', 'Missing information')
      : o.confirmed
        ? L('Problema confirmado', 'Confirmed problem')
        : L('Duda sin confirmar', 'Unconfirmed doubt');
  const KIND = L(
    { metodologica: 'metodológica' },
    {
      asociativa: 'associative',
      descriptiva: 'descriptive',
      predictiva: 'predictive',
      metodologica: 'methodological',
    },
  );
  const quoted = (s) => L(`«${s}»`, `“${s}”`);
  const plain = (s) =>
    String(s || '')
      .toLowerCase()
      .replace(/^\d+[_\s-]*/, '')
      .replace(/[_\s]+/g, ' ')
      .trim();

  const want = B.articulo;
  const art = B.articulos.find((x) => x.codigo === want) || B.articulos[0],
    col = B.coleccion,
    claims = art.afirmaciones;
  const VCLS = { verificada: 'v-verificada', no_evaluable: 'v-no_evaluable', contradicha: 'v-contradicha' };
  const PLURAL = { verificada: 'Verificadas', no_evaluable: 'No evaluables', contradicha: 'Contradichas' };
  const CONF = { alta: 3, media: 2, baja: 1 };
  const CONF_EN = { alta: 'high', media: 'medium', baja: 'low' };
  const confLabel = (c) => L(`confianza ${c}`, `${CONF_EN[c] || c} confidence`);
  const pips = (c) =>
    `<span class="pips" aria-hidden="true">${[1, 2, 3].map((k) => `<i${k <= CONF[c] ? ' class="on"' : ''}></i>`).join('')}</span>`;
  const kind = (a) => obsLabel(a.observacion);
  const weight = (a) =>
    a.duda ? (a.hallazgos.confirmado ? 4 : a.hallazgos.incierto ? 2 : 1) + (a.hallazgos.mayor ? 4 : 0) : 0;
  const major = (a) =>
    a.hallazgos.mayor
      ? plural(
          a.hallazgos.mayor,
          L('hallazgo mayor', 'major finding'),
          L('hallazgos mayores', 'major findings'),
        )
      : '';
  const [recEs, recEn] = split(B.etiquetas.recomendacion[art.recomendacion] || art.recomendacion_label),
    rec = L(recEs, recEn || recEs);
  const dossier = `${base}/${encodeURIComponent(art.codigo)}/dossier`;
  const state = { sel: null, filter: null, order: 'numero', par: null };

  document.title = `basis · ${art.corto}`;
  $('#q-res').innerHTML = `${icon('lines')}<span>${L('Resumen', 'Summary')}</span>`;
  $('#q-hecho').innerHTML = `${icon('how')}<span>${L('Cómo se hizo', 'How it was made')}</span>`;
  $('#q-res').setAttribute('aria-label', L('Resumen del artículo', 'Paper summary'));
  $('#q-hecho').setAttribute('aria-label', L('Cómo se hizo la revisión', 'How the review was made'));
  if (B.articulos.length > 1) {
    const back = $('.bar .back');
    back.href = base;
    back.setAttribute('aria-label', L('Volver a la colección', 'Back to the collection'));
    back.dataset.tip = L('Volver a la colección', 'Back to the collection');
    back.removeAttribute('data-en-label');
    back.removeAttribute('data-en-tip');
  }
  $('#run').textContent =
    basisRun(art.segundos, art.coste, art.hecho, secs, usd);
  $('#resumen').textContent = art.resumen;
  $('#pop-hecho').innerHTML = basisHecho(art.hecho);

  $('#top').innerHTML =
    `<span class="code">${esc(art.codigo)}</span><span class="tipo">${esc(art.tema)}</span>`;
  $('#nombre').textContent = art.corto;
  $('#ptit').textContent = art.titulo;
  $('#ptit').hidden = art.fallido || plain(art.titulo) === plain(art.corto);
  const d = art.datos,
    tot = d.ok + d.fallo + d.duda + d.descartada + d.no;
  $('#recrow').innerHTML =
    `${art.fallido ? `<span class="rec"><span class="rl">${L('No se pudo revisar', 'Could not be reviewed')}</span></span>` : `<span class="rec r-${esc(art.recomendacion)}"><span class="rl">${esc(rec)}</span><span class="cf">${pips(art.confianza)}${confLabel(art.confianza)}</span></span>`}
    <span class="ctx">${[
      art.archivos
        ? `${icon('file')}${plural(art.archivos, L('archivo leído', 'file read'), L('archivos leídos', 'files read'))}`
        : '',
      claims.length ? plural(claims.length, L('afirmación', 'claim'), L('afirmaciones', 'claims')) : '',
      tot
        ? `${plural(tot, L('comprobación de datos', 'data check'), L('comprobaciones de datos', 'data checks'))}: ${basisChecks(d)}`
        : '',
    ]
      .filter(Boolean)
      .map((x) => `<span>${x}</span>`)
      .join('')}</span>`;

  $('#counts').innerHTML = ['verificada', 'no_evaluable', 'contradicha']
    .map((v, i) => {
      const n = claims.filter((a) => a.veredicto === v).length,
        [name, en] = split(B.etiquetas.veredicto[v]);
      return `<button class="count ${VCLS[v]}${n ? '' : ' zero'}" type="button" data-v="${v}" aria-pressed="false" style="--i:${i}"><b>${n}</b><span><span class="hl">${L(n === 1 ? name : PLURAL[v], name)}</span>${en ? `<small>(${esc(en)})</small>` : ''}</span></button>`;
    })
    .join('');

  $('#why-h').textContent = art.fallido
    ? L('Qué pasó', 'What happened')
    : L(
        `Por qué ${rec.toLowerCase()}`,
        `Why ${art.recomendacion?.startsWith('revision') ? 'a ' : ''}${rec.toLowerCase()}`,
      );
  $('#motivo').textContent = art.fallido ? art.errores.join(' ') : art.motivo;
  $('#falta').innerHTML = [
    art.falta
      ? `<b>${L('Evidencia que falta.', 'Missing evidence.')}</b> ${esc(cap(art.falta).replace(/\.*$/, '.'))}`
      : '',
    art.incidencias.length
      ? `<b>${L('Incidencias.', 'Issues.')}</b> ${art.incidencias.map(esc).join(' ')}`
      : '',
  ]
    .filter(Boolean)
    .join('<br>');
  $('#go').href = dossier;
  $('#go').hidden = art.fallido;
  $('#counts').hidden = !claims.length;
  $('.rail').hidden = !claims.length;

  const notes = claims.filter((a) => a.duda).map((a, i) => ({ n: i + 1, a }));
  const noteOf = (a) => notes.find((x) => x.a === a);
  $('#notes').innerHTML = notes
    .map(
      ({ n, a }, i) =>
        `<li><button class="note" type="button" id="n${n}" data-n="${n}" aria-expanded="false" style="--i:${i + 1}"><b>${n}</b><span><span class="na"><b>${esc(a.id)}</b><span>${kind(a)}</span>${major(a) ? `<span class="pencil">${major(a)}</span>` : ''}</span><span class="nt clip">${esc(a.duda)}</span></span></button></li>`,
    )
    .join('');
  $('.obs').hidden = !notes.length;

  const grid = $('#grid'),
    dialcell = $('#dialcell');
  const snug = () => {
    grid.classList.remove('tight');
    if (fixed()) grid.classList.toggle('tight', grid.scrollHeight > grid.clientHeight + 1);
  };
  grid.style.setProperty('--rows', Math.ceil((claims.length + 1) / 2));
  const entries = claims.map((a, i) => {
    const [es, en] = split(B.etiquetas.veredicto[a.veredicto]),
      fn = noteOf(a);
    const el = document.createElement('article');
    el.className = `entry ${VCLS[a.veredicto]}`;
    el.dataset.id = a.id;
    el.style.setProperty('--i', i);
    el.innerHTML = `<p class="top"><button class="open" type="button" aria-expanded="false" aria-controls="ficha" aria-label="${esc(a.id)}, ${esc(es)}: ${L('ver la afirmación', 'view the claim')}">${esc(a.id)}</button><span class="tipo">${esc(KIND[a.tipo] || a.tipo)}</span><span class="cf">${pips(a.confianza)}${confLabel(a.confianza)}</span>${fn ? `<a class="fn" href="#n${fn.n}" data-n="${fn.n}" aria-label="${L('Observación', 'Observation')} ${fn.n}: ${kind(a)}">${fn.n}</a>` : ''}</p>
      <p class="ct"><span class="u">${esc(a.texto)}</span></p>
      <p class="cv"><b>${esc(es)}</b>${en ? ` (${esc(en)})` : ''}</p>`;
    return { a, el };
  });
  const entry = (id) => entries.find((e) => e.a.id === id);
  dialcell.style.setProperty('--i', claims.length);

  const ORDER = {
    numero: (x, y) => claims.indexOf(x.a) - claims.indexOf(y.a),
    confianza: (x, y) =>
      CONF[y.a.confianza] - CONF[x.a.confianza] || claims.indexOf(x.a) - claims.indexOf(y.a),
    dudas: (x, y) => weight(y.a) - weight(x.a) || claims.indexOf(x.a) - claims.indexOf(y.a),
  };
  const place = () => {
    grid.replaceChildren(...[...entries].sort(ORDER[state.order]).map((e) => e.el), dialcell);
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
      const p = before.get(e),
        q = e.el.getBoundingClientRect(),
        dx = p.left - q.left,
        dy = p.top - q.top;
      if (dx || dy)
        e.el.animate([{ translate: `${dx}px ${dy}px` }, { translate: '0 0' }], {
          duration: 600,
          easing: 'cubic-bezier(0.22, 1.2, 0.36, 1)',
        });
    });
  }
  $$('.rail button').forEach((b) => b.addEventListener('click', () => sortBy(b.dataset.o)));
  place();

  const rays = [],
    groups = Object.fromEntries(claims.map((a) => [a.id, []])),
    loose = [];
  (C[art.codigo] || []).forEach((c) => {
    const k = c.de.find((x) => groups[x]);
    k ? groups[k].push(c) : loose.push(c);
  });
  claims.forEach((a) => groups[a.id].forEach((c) => rays.push({ a, c, g: a.id })));
  loose.forEach((c) => rays.push({ a: null, c, g: '' }));
  const svg = $('#rays'),
    ring = $('#ring'),
    LEN = { alta: 28, media: 21, baja: 14 },
    RI = 86,
    GAP = 5;
  {
    const parts = new Set(rays.map((r) => r.g)).size,
      step = (360 - GAP * parts) / rays.length;
    let ang = -90 + GAP / 2,
      prev = null,
      s = '<circle class="dots" cx="120" cy="120" r="76"/>';
    rays.forEach((r, n) => {
      if (prev !== null && prev !== r.g) ang += GAP;
      prev = r.g;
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
  dialcell.hidden = !rays.length;
  const num = $('#num');
  num.textContent = rays.length;
  if (!calm && rays.length) {
    const t0 = performance.now() + 250,
      dur = 900;
    const tick = (t) => {
      const p = Math.min(1, Math.max(0, (t - t0) / dur));
      num.textContent = Math.round(rays.length * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(tick);
    };
    num.textContent = 0;
    requestAnimationFrame(tick);
  }

  const peek = $('#peek');
  function showPeek(html, r) {
    peek.innerHTML = html;
    peek.classList.add('on');
    const w = peek.offsetWidth,
      h = peek.offsetHeight,
      m = 12;
    let x = (r.left + r.right) / 2 - w / 2,
      y = r.top - h - m;
    if (y < 8) y = r.bottom + m;
    peek.style.translate = `${Math.round(Math.max(8, Math.min(innerWidth - w - 8, x)))}px ${Math.round(Math.max(8, Math.min(innerHeight - h - 8, y)))}px`;
  }
  const hidePeek = () => peek.classList.remove('on');
  addEventListener('scroll', hidePeek, { passive: true, capture: true });

  let live = -1;
  function lightRay(n) {
    if (n === live) return;
    if (live >= 0) rays[live].el.classList.remove('on');
    live = n;
    entries.forEach((e) => e.el.classList.toggle('linked', n >= 0 && rays[n].a === e.a));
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
      `<p class="ph"><span>${r.a ? esc(r.a.id) : L('Datos y método', 'Data and methods')}</span></p><p class="pq">${quoted(esc(r.c.t))}</p><p class="pm">${esc(r.c.d)}</p>`,
      { left: x - 6, right: x + 6, top: y - 6, bottom: y + 6 },
    );
  }
  ring.addEventListener('pointermove', (e) => {
    const box = svg.getBoundingClientRect(),
      k = 240 / box.width,
      x = (e.clientX - box.left) * k - 120,
      y = (e.clientY - box.top) * k - 120,
      dist = Math.hypot(x, y);
    if (dist < RI - 14 || dist > 122) {
      lightRay(-1);
      return;
    }
    let ang = (Math.atan2(y, x) * 180) / Math.PI;
    if (ang < -90) ang += 360;
    let best = 0,
      gap = 999;
    rays.forEach((r, n) => {
      const q = Math.abs(r.ang - ang);
      if (q < gap) {
        gap = q;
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
  const fadeRays = (id) => {
    if (state.filter) return;
    const k = id ?? state.sel;
    rays.forEach((r) => r.el.classList.toggle('faint', !!k && (!r.a || r.a.id !== k)));
  };

  function filter(v) {
    state.filter = v;
    $$('.count').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === v)));
    entries.forEach((e) => e.el.classList.toggle('dim', !!v && e.a.veredicto !== v));
    if (v) rays.forEach((r) => r.el.classList.toggle('faint', !r.a || r.a.veredicto !== v));
    else fadeRays(null);
  }
  $$('.count').forEach((b) =>
    b.addEventListener('click', () => filter(state.filter === b.dataset.v ? null : b.dataset.v)),
  );

  function linkNote(n, on) {
    const x = n && notes[n - 1];
    const show = on && x ? x : state.par && notes[state.par - 1];
    grid.classList.toggle('has-par', !!show);
    entries.forEach((e) => e.el.classList.toggle('linked', !!show && show.a === e.a));
    $$('.note').forEach((b) => b.classList.toggle('on', !!show && b.dataset.n == show.n));
    $('#notes').classList.toggle('has-par', !!show);
    $$('.fn').forEach((f) => f.classList.toggle('on', !!show && f.dataset.n == show.n));
  }
  function pin(n) {
    state.par = state.par === n ? null : n;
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

  const why = $('#why'),
    more = $('#more'),
    motivo = $('#motivo');
  more.addEventListener('click', () => {
    const all = why.classList.toggle('open');
    more.setAttribute('aria-expanded', String(all));
    $('span', more).textContent = all ? L('Ver menos', 'Show less') : L('Ver más', 'Show more');
    fit();
  });

  const ficha = $('#ficha'),
    rest = $('#rest');
  function paint(a) {
    const [es, en] = split(B.etiquetas.veredicto[a.veredicto]);
    const meta = [
      plural(a.citas, L('cita', 'quote'), L('citas', 'quotes')),
      a.recalculos
        ? plural(a.recalculos, L('recálculo', 'recalculation'), L('recálculos', 'recalculations'))
        : '',
      a.preguntas
        ? L(
            `${plural(a.preguntas, 'pregunta', 'preguntas')} para los autores`,
            `${plural(a.preguntas, 'question', 'questions')} for the authors`,
          )
        : '',
    ]
      .filter(Boolean)
      .join(' · ');
    ficha.innerHTML = `<div class="f-top"><span><b>${esc(a.id)}</b> · ${esc(KIND[a.tipo] || a.tipo)} · ${esc(art.corto)}</span><button class="x" type="button" aria-label="${L('Cerrar la afirmación', 'Close the claim')}">${icon('close')}</button></div>
      <div class="f-body">
        <h2 tabindex="-1">${esc(a.texto)}</h2>
        <p class="fv"><span class="chip ${VCLS[a.veredicto]}">${esc(es)}${en ? ` <small>(${esc(en)})</small>` : ''}</span><span class="cf">${pips(a.confianza)}${confLabel(a.confianza)}</span></p>
        <div class="f-sec"><h3 class="lbl">${L('Por qué', 'Why')}</h3><p class="clip" id="f-motivo">${esc(a.motivo)}</p><button class="more" type="button" aria-expanded="false" aria-controls="f-motivo">${L('Ver más', 'Show more')}${icon('down')}</button></div>
        ${a.cita ? `<figure class="f-sec quote"><h3 class="lbl">${L('En el artículo', 'In the paper')}</h3><blockquote>${quoted(esc(a.cita.texto))}</blockquote><figcaption>${esc(a.cita.donde)}</figcaption></figure>` : ''}
        ${a.observaciones.map((o) => `<div class="f-sec f-obs${o.confirmed || o.missing ? '' : ' open-q'}"><h3 class="lbl">${obsLabel(o)}${o.major ? L(' · mayor', ' · major') : ''}</h3><p>${esc(o.text)}</p></div>`).join('')}
        <p class="meta">${meta}</p>
      </div>
      <a class="btn" href="${dossier}" target="_top">${L('Abrir dossier', 'Open dossier')}${icon('arrow')}</a>`;
    $('.x', ficha).addEventListener('click', () => {
      choose(null);
      $('.open', entry(a.id).el).focus();
    });
    const fm = $('#f-motivo'),
      b = $('.more', ficha);
    b.addEventListener('click', () => {
      const all = fm.classList.toggle('all');
      b.setAttribute('aria-expanded', String(all));
      b.firstChild.textContent = all ? L('Ver menos', 'Show less') : L('Ver más', 'Show more');
    });
  }
  function choose(id) {
    state.sel = id;
    if (id && state.par) {
      state.par = null;
      linkNote(null, false);
    }
    grid.classList.toggle('has-sel', !!id);
    entries.forEach((e) => {
      const on = e.a.id === id;
      e.el.classList.toggle('sel', on);
      $('.open', e.el).setAttribute('aria-expanded', String(on));
    });
    hidePeek();
    fadeRays(null);
    if (id) {
      paint(entry(id).a);
      rest.hidden = true;
      ficha.hidden = false;
      const fm = $('#f-motivo');
      $('.more', ficha).hidden = fm.scrollHeight <= fm.clientHeight + 2;
      if (!fixed()) ficha.scrollIntoView({ block: 'start', behavior: calm ? 'auto' : 'smooth' });
    } else {
      ficha.hidden = true;
      rest.hidden = false;
      fit();
    }
    history.replaceState(null, '', location.pathname + location.search + (id ? `#${id}` : ''));
  }

  entries.forEach(({ a, el }) => {
    $('.open', el).addEventListener('click', () => choose(state.sel === a.id ? null : a.id));
    el.addEventListener('pointerenter', () => fadeRays(a.id));
    el.addEventListener('pointerleave', () => fadeRays(null));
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
    list.style.overflow = '';
    more.hidden =
      !$('#falta').innerHTML &&
      motivo.scrollHeight <= motivo.clientHeight + 2 &&
      !why.classList.contains('open');
    if (!fixed() || rest.hidden) return;
    const set = (n) => list.style.setProperty('--lineas', n),
      fits = () => list.scrollHeight <= list.clientHeight + 1;
    let n = 1;
    set(n);
    if (!fits()) {
      list.style.overflow = 'auto';
      return;
    }
    while (n < 7 && (set(n + 1), fits())) n++;
    set(n);
  }

  addEventListener('keydown', (e) => {
    if (e.key !== 'Escape' || document.querySelector(':popover-open')) return;
    if (state.sel) {
      const id = state.sel;
      choose(null);
      $('.open', entry(id).el).focus();
    } else if (state.par) {
      const n = state.par;
      pin(n);
      $(`#n${n}`).setAttribute('aria-expanded', 'false');
    }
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
  else fit();
})();
