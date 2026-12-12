// New game pages: warn as soon as the same player is picked twice (owner review of yamb-002).
// Works on any <form data-one-per-player>. The server checks it too (OnePerPlayerFormSet).
(function () {
  'use strict';
  const form = document.querySelector('form[data-one-per-player]');
  if (!form) return;
  let lastChanged = null;

  const tidy = (name) => name.trim().replace(/\s+/g, ' ');

  // The picked name, or the typed one for "Add a new player".
  function playerName(select) {
    if (select.value === 'new') {
      const typed = form.querySelector(`input[name="${select.name}_new"]`);
      return typed ? tidy(typed.value) : '';
    }
    return select.value ? tidy(select.selectedOptions[0].text) : '';
  }

  function isRemoved(select) {
    const box = form.querySelector(`input[name="${select.name.replace(/-player$/, '-DELETE')}"]`);
    return Boolean(box && box.value);
  }

  function warn(select, name) {
    const message = document.createElement('div');
    message.className = 'field-error same-player-warning';
    message.setAttribute('role', 'alert');
    message.textContent = `${name} is already in this game. Pick a different player.`;
    const heading = select.closest('h3');
    if (heading) heading.after(message);
    else select.parentNode.append(message);
  }

  function check() {
    form.querySelectorAll('.same-player-warning').forEach((message) => message.remove());
    const byName = new Map();
    form.querySelectorAll('select[name$="-player"]').forEach((select) => {
      const name = playerName(select);
      if (!name || isRemoved(select)) return;
      const key = name.toLowerCase();
      byName.set(key, [...(byName.get(key) || []), select]);
    });
    byName.forEach((selects) => {
      if (selects.length < 2) return;
      // Warn where the choice was just made, otherwise at the later ones.
      const here = selects.includes(lastChanged) ? [lastChanged] : selects.slice(1);
      here.forEach((select) => warn(select, playerName(selects[0])));
    });
    return form.querySelector('.same-player-warning');
  }

  form.addEventListener('change', (e) => {
    const name = e.target.name || '';
    if (!/-player(_new)?$/.test(name)) return;
    lastChanged = form.querySelector(`select[name="${name.replace(/_new$/, '')}"]`);
    check();
  });
  // While retyping a new player's name: drop the warning at once, so the page doesn't shift under
  // a click on Save.
  form.addEventListener('input', (e) => {
    if (/-player_new$/.test(e.target.name || '') && form.querySelector('.same-player-warning')) check();
  });
  form.addEventListener('click', (e) => {
    // Removing a row can solve it.
    if (e.target.closest('.remove-scoresheet, .delete-row')) setTimeout(check);
  });
  // Capture: comes before the page's own question about unfinished sheets.
  form.addEventListener('submit', (e) => {
    const warning = check();
    if (!warning) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    warning.scrollIntoView({ block: 'center' });
  }, true);
})();
