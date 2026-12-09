(() => {
  const en = document.documentElement.lang === 'en';
  window.basisLang = en ? 'en' : 'es';
  window.basisLocale = en ? 'en-US' : 'es-ES';
  window.L = (es, english) => (en ? english : es);
  window.basisSetLang = (lang) => {
    document.cookie = `basis_idioma=${lang === 'en' ? 'en' : 'es'}; path=/; max-age=31536000; samesite=strict`;
  };
  if (!en) return;
  const ATTRS = {
    'data-en-label': 'aria-label',
    'data-en-tip': 'data-tip',
    'data-en-title': 'title',
    'data-en-placeholder': 'placeholder',
    'data-en-alt': 'alt',
  };
  const swap = () => {
    for (const el of document.querySelectorAll('[data-en]')) el.textContent = el.dataset.en;
    for (const [from, to] of Object.entries(ATTRS))
      for (const el of document.querySelectorAll(`[${from}]`)) el.setAttribute(to, el.getAttribute(from));
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', swap, { once: true });
  else swap();
})();
