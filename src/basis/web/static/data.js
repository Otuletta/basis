(() => {
  const all = JSON.parse(document.getElementById('datos').textContent);
  if (all.articulos) {
    window.BASIS_COLECCION = all;
    window.BASIS_CITAS = all.citas || {};
  } else window.BASIS = all;

  const PROVIDERS = { anthropic: 'Anthropic', openai: 'OpenAI', gemini: 'Gemini', local: 'Local' };
  window.basisProvider = (key) => PROVIDERS[key] || key || '';

  window.basisRun = (seconds, cost, h, secs, usd) =>
    h?.repeticion
      ? L('Repetición sin coste', 'Free replay')
      : `${secs(seconds)} · ${h?.local ? L('sin coste', 'no cost') : usd(cost)}`;

  window.basisChecks = (d) => {
    const said = [
      [d.ok, L('coincide', 'matches'), L('coinciden', 'match')],
      [d.fallo, L('no coincide', 'does not match'), L('no coinciden', 'do not match')],
      [
        d.duda,
        L('con una discrepancia sin confirmar', 'with an unconfirmed mismatch'),
        L('con discrepancias sin confirmar', 'with unconfirmed mismatches'),
      ],
      [
        d.descartada,
        L('con una discrepancia descartada', 'with a dismissed mismatch'),
        L('con discrepancias descartadas', 'with dismissed mismatches'),
      ],
      [d.no, L('no se pudo ejecutar', 'could not run'), L('no se pudieron ejecutar', 'could not run')],
    ]
      .filter(([n]) => n)
      .map(([n, one, many]) => `${n} ${n === 1 ? one : many}`);
    return said.length > 1 ? `${said.slice(0, -1).join(', ')}${L(' y ', ' and ')}${said.at(-1)}` : said.join('');
  };
})();
