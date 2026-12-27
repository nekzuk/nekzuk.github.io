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
  const toolbar = dialog.querySelector('.dialog-top');
  const closeButton = dialog.querySelector('.dialog-close');
  const viewport = document.createElement('div');
  viewport.className = 'dialog-viewport';
  viewport.setAttribute('role', 'region');
  viewport.setAttribute('aria-labelledby', 'image-dialog-title');
  dialogImage.replaceWith(viewport);
  viewport.append(dialogImage);

  const sizeButton = document.createElement('button');
  sizeButton.type = 'button';
  sizeButton.className = 'dialog-size';
  closeButton.before(sizeButton);
  closeButton.autofocus = true;
  const english = root.lang === 'en';
  let preview;
  let manualSize = false;

  function setActualSize(actual) {
    viewport.classList.toggle('actual-size', actual);
    viewport.tabIndex = actual ? 0 : -1;
    sizeButton.textContent = actual
      ? (english ? 'Fit image' : '全体表示')
      : (english ? 'Actual size' : '原寸表示');
    viewport.scrollTo(0, 0);
  }

  function updateSize() {
    if (!dialog.open || !dialogImage.naturalWidth) return;
    dialog.style.setProperty('--toolbar-height', toolbar.offsetHeight + 'px');
    if (manualSize) return;
    // Measuring the fitted image temporarily removes the scrollable area.
    const { scrollLeft, scrollTop } = viewport;
    setActualSize(false);
    const fitted = dialogImage.getBoundingClientRect().width;
    // Samples may use object-fit: contain inside a wider frame.
    const bounds = preview.getBoundingClientRect();
    const shown = Math.min(bounds.width, bounds.height * dialogImage.naturalWidth / dialogImage.naturalHeight);
    sizeButton.hidden = fitted >= dialogImage.naturalWidth - 1;
    if (!sizeButton.hidden && fitted < shown * 1.25) {
      setActualSize(true);
      viewport.scrollTo(scrollLeft, scrollTop);
    }
  }
  sizeButton.addEventListener('click', () => {
    manualSize = true;
    setActualSize(!viewport.classList.contains('actual-size'));
  });
  dialogImage.addEventListener('load', updateSize);
  window.addEventListener('resize', updateSize);

  document.querySelectorAll('[data-zoom]').forEach(link => {
    link.addEventListener('click', event => {
      event.preventDefault();
      preview = link.querySelector('img');
      manualSize = false;
      sizeButton.hidden = false;
      setActualSize(false);
      dialogImage.src = link.href;
      dialogImage.alt = preview.alt;
      document.getElementById('image-dialog-title').textContent = link.dataset.zoomTitle;
      dialog.showModal();
      if (dialogImage.complete) updateSize();
    });
  });
  closeButton.addEventListener('click', () => dialog.close());
  // Close when the backdrop (outside the dialog box) is clicked.
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) dialog.close();
  });
})();
