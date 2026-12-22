(() => {
  'use strict';
  const root = document.documentElement;
  function setupSwitcher(buttonSelector, panelSelector, buttonKey, panelKey, initial) {
    const buttons = Array.from(document.querySelectorAll(buttonSelector));
    const panels = Array.from(document.querySelectorAll(panelSelector));
    if (!buttons.length || !panels.length) return;
    function select(value) {
      buttons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset[buttonKey] === value)));
      panels.forEach(panel => { panel.hidden = panel.dataset[panelKey] !== value; });
    }
    buttons.forEach(button => button.addEventListener('click', () => select(button.dataset[buttonKey])));
    // Use the first tab unless a valid initial value is specified.
    select(buttons.some(button => button.dataset[buttonKey] === initial) ? initial : buttons[0].dataset[buttonKey]);
    buttons[0].parentElement.hidden = false;
  }
  setupSwitcher('[data-sample]', '[data-sample-panel]', 'sample', 'samplePanel');
  setupSwitcher('[data-ui]', '[data-ui-panel]', 'ui', 'uiPanel', 'light');
  root.classList.add('enhanced');

  // Show a hint while the in-page menu has more links to the right.
  const sectionNav = document.querySelector('.section-nav-inner');
  if (sectionNav) {
    const updateHint = () => {
      const remaining = sectionNav.scrollWidth - sectionNav.clientWidth - sectionNav.scrollLeft;
      sectionNav.classList.toggle('has-more', remaining > 2);
    };
    sectionNav.addEventListener('scroll', updateHint, { passive: true });
    window.addEventListener('resize', updateHint);
    window.addEventListener('load', updateHint);
    updateHint();
  }

  const dialog = document.querySelector('.image-dialog');
  const dialogImage = dialog.querySelector('img');
  document.querySelectorAll('[data-zoom]').forEach(link => {
    link.addEventListener('click', event => {
      event.preventDefault();
      dialogImage.src = link.href;
      dialogImage.alt = link.querySelector('img').alt;
      document.getElementById('image-dialog-title').textContent = link.dataset.zoomTitle;
      dialog.showModal();
    });
  });
  dialog.querySelector('.dialog-close').addEventListener('click', () => dialog.close());
  // Close when the backdrop (outside the dialog box) is clicked.
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) dialog.close();
  });
})();
