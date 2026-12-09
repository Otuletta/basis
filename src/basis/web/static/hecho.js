(() => {
  const esc = (s) =>
    String(s ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
  const n2 = new Intl.NumberFormat(basisLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const usd = (x) => `${n2.format(x)} USD`;
  const secs = (x) => {
    x = Math.round(x);
    return x < 60 ? `${x} s` : `${Math.floor(x / 60)} min${x % 60 ? ` ${x % 60} s` : ''}`;
  };
  const pl = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  const joined = (xs) =>
    xs.length > 1 ? `${xs.slice(0, -1).join(', ')}${L(' y ', ' and ')}${xs.at(-1)}` : xs[0] || '';
  const day = (iso) =>
    iso
      ? new Intl.DateTimeFormat(basisLocale, { day: 'numeric', month: 'long', year: 'numeric' }).format(
          new Date(iso),
        )
      : '';
  const calls = (n) => L(pl(n, 'llamada', 'llamadas'), pl(n, 'call', 'calls'));
  const title = L('Cómo se hizo', 'How it was made');
  const STEPS = [5, 10, 15, 20, 30, 60, 120, 180, 300, 600, 900, 1800, 3600];
  const tick = (t, step) => (step >= 60 ? `${t / 60} min` : `${t} s`);
  const tone = (k, n) =>
    `color-mix(in oklab, var(--ink-2) ${n < 2 ? 100 : Math.round(34 + (66 * k) / (n - 1))}%, var(--paper-3))`;

  window.basisHecho = (h) => {
    const rec = h.repeticion;
    const free = h.local || rec;
    const cost = (x) => (free ? '' : usd(x));
    const reused = (n) =>
      rec ? L(pl(n, 'grabada', 'grabadas'), `${n} recorded`) : L(pl(n, 'reutilizada', 'reutilizadas'), `${n} reused`);
    const from = rec ? L('de la grabación', 'from the recording') : L('de la caché local', 'from the local cache');
    const g = h.grabada || {};
    const then =
      g.segundos != null && g.coste != null
        ? L(
            ` La revisión grabada${g.inicio ? ` el ${day(g.inicio)}` : ''} tardó ${secs(g.segundos)} y costó ${usd(g.coste)}.`,
            ` The recorded review${g.inicio ? ` of ${day(g.inicio)}` : ''} took ${secs(g.segundos)} and cost ${usd(g.coste)}.`,
          )
        : '';
    const cached = rec
      ? `<p class="hh-note">${L('Repite una revisión grabada sin llamar a ningún modelo: cada respuesta sale de la grabación y todo lo demás se vuelve a calcular.', 'It replays a recorded review without calling any model: every reply comes from the recording and everything else is computed again.')}${then}</p>`
      : h.cache
        ? `<p class="hh-note">${L(`${h.cache} de ${h.llamadas} respuestas se reutilizaron de la caché local: no se pagaron ni tardaron.`, `${h.cache} of ${h.llamadas} replies were reused from the local cache: not paid for and instant.`)}</p>`
        : '';
    const head = [
      ...(rec ? [L('Repetición sin coste', 'Free replay')] : [secs(h.segundos), free ? L('sin coste', 'no cost') : usd(h.coste)]),
      h.citas
        ? L(
            pl(h.citas, 'cita comprobada', 'citas comprobadas'),
            pl(h.citas, 'quote checked', 'quotes checked'),
          )
        : '',
      h.archivos
        ? L(pl(h.archivos, 'archivo leído', 'archivos leídos'), pl(h.archivos, 'file read', 'files read'))
        : '',
    ]
      .filter(Boolean)
      .join(' · ');
    const who = [basisProvider(h.proveedor), day(h.inicio)].filter(Boolean).join(' · ');
    const n = h.modelos.length;
    const legend = `<p class="hh-legend">${h.modelos.map((m, k) => `<span><i style="--c:${tone(k, n)}"></i>${esc(m.nombre)}${m.llamadas ? `<small>${calls(m.llamadas)}</small>` : ''}</span>`).join('')}</p>`;
    if (!h.etapas.length)
      return `<h2>${title}</h2><p class="hh-meta">${esc(head)}</p><p class="hh-meta">${esc(who)}</p>${legend}${cached}`;

    const T = Math.max(h.duracion, 1);
    const step = STEPS.find((s) => T / s <= 6) || 3600;
    const ticks = Array.from({ length: Math.floor(T / step) + 1 }, (_, k) => k * step);
    const pct = (x) => `${((x / T) * 100).toFixed(3)}%`;
    const rows = h.etapas
      .map((st) => {
        const pitch = st.pistas <= 6 ? 9 : Math.max(2, Math.floor(54 / st.pistas));
        const bar = pitch >= 6 ? pitch - 3 : Math.max(1.5, pitch - 1);
        const models = joined(st.modelos.map((k) => h.modelos[k].nombre));
        const bars = st.rayas
          .map(
            ([s, e, k, lane, c]) =>
              `<i style="left:${pct(s)};width:${pct(e - s)};top:${lane * pitch}px;--c:${tone(k, n)};--d:${Math.round((s / T) * 520)}ms" title="${esc(`${st.nombre} · ${h.modelos[k].nombre} · ${secs(e - s)}${cost(c) ? ` · ${usd(c)}` : ''}`)}"></i>`,
          )
          .join('');
        const live = st.llamadas - st.cache;
        const said = live
          ? `${st.nombre}: ${calls(live)} ${L(`entre el segundo ${Math.round(st.inicio)} y el ${Math.round(st.fin)}, con`, `from second ${Math.round(st.inicio)} to ${Math.round(st.fin)}, with`)} ${models}${cost(st.coste) ? `, ${usd(st.coste)}` : ''}${st.cache ? `${L(', y ', ', and ')}${reused(st.cache)} ${from}` : ''}.`
          : `${st.nombre}: ${calls(st.llamadas)}, ${st.llamadas > 1 ? `${L('todas', 'all')} ` : ''}${from}.`;
        return `<div class="hh-row"><p class="hh-lab"><b>${esc(st.corto)}</b><span>${[calls(st.llamadas), st.cache ? reused(st.cache) : '', live ? cost(st.coste) : ''].filter(Boolean).join(' · ')}</span></p><div class="hh-track" style="--h:${(st.pistas - 1) * pitch + bar}px;--bar:${bar}px" role="img" aria-label="${esc(said)}">${live ? bars : `<span class="hh-cached">${from[0].toUpperCase() + from.slice(1)}</span>`}</div></div>`;
      })
      .join('');
    return `<h2>${title}</h2>
      <p class="hh-meta">${esc(head)}</p>
      <p class="hh-meta">${esc(who)}</p>
      <div class="hh-chart"><div class="hh-grid" aria-hidden="true">${ticks.map((t) => `<i style="left:${pct(t)}"></i>`).join('')}</div>${rows}</div>
      <div class="hh-axis" aria-hidden="true">${ticks.map((t) => `<span style="left:${pct(t)}">${tick(t, step)}</span>`).join('')}</div>
      ${legend}${cached}`;
  };
})();
