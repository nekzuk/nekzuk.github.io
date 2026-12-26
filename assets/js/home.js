(() => {
  'use strict';
  document.querySelectorAll('[data-site-lang]').forEach((link) => {
    function selectLanguage() {
      // Language pairs share section IDs. The illustrated manual also uses #/map/ routes.
      let id = '';
      try { id = decodeURIComponent(location.hash.slice(1)); } catch (_) {}
      const mapSection = id.startsWith('/map/') && Array.from(document.querySelectorAll('.rg[data-id]'))
        .some((item) => item.dataset.id === id.slice(5));
      const keepSection = (id && document.getElementById(id)) || mapSection;
      link.hash = keepSection ? location.hash : '';
      try { localStorage.setItem('site_lang', link.dataset.siteLang); } catch (_) {}
    }

    link.addEventListener('click', selectLanguage);
    link.addEventListener('auxclick', (event) => {
      if (event.button === 1) selectLanguage();
    });
  });
})();
