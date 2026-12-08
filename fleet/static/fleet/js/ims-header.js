(() => {
  const header = document.querySelector('.ims-header');
  if (!header) return;
  const switcher = header.querySelector('.ims-app-switcher');
  // Meni se otvara i zatvara samo klikom na „Moduli” (07.12.2026.): otvaranje prelaskom miša je zbunjivalo korisnike.
  // Zatvara se klikom van menija, tasterom Escape ili kad fokus (Tab) pređe na element van menija;
  // klik na prazan deo menija ga ne zatvara (relatedTarget je tada prazan).
  switcher.addEventListener('focusout', (event) => {
    if (event.relatedTarget && !switcher.contains(event.relatedTarget)) switcher.open = false;
  });
  const active = switcher.querySelector('.nav-link.active');
  if (active) {
    active.setAttribute('aria-current', 'page');
    header.querySelector('[data-current-module]').textContent = active.textContent.trim();
    const icon = active.querySelector('i');
    if (icon) {
      header.querySelector('[data-current-module-icon]').className = icon.className;
    }
  }
  document.addEventListener('click', (event) => {
    if (!switcher.contains(event.target)) switcher.open = false;
  });
  header.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && switcher.open) {
      switcher.open = false;
      switcher.querySelector('summary').focus();
    }
  });
})();
