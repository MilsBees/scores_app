// The player dropdown in the game forms (shared-004b part 3). See accounts/player_picker.py.
//
// Every <select data-player-picker> arrives with everyone in it. This script:
// - folds the "Other players" group away, unless the chosen player is in it;
// - shows it again for every dropdown when [data-show-all-players] is clicked;
// - shows it again, plus the "New player name" box, when "Can't find someone?" is chosen.
// Rows added later by a page's own "+ Add" button are picked up automatically, as long as their
// <select> has the data-player-picker attribute. Without this script everyone is simply listed.
(function () {
  'use strict';
  var NEW = 'new';
  var OTHERS = 'Other players';
  var allOptions = null;  // every option, copied from the first dropdown before folding
  var showAll = false;

  function otherGroup(select) {
    return select.querySelector('optgroup[label="' + OTHERS + '"]');
  }

  function rememberAllOptions(select) {
    if (allOptions !== null || !otherGroup(select)) return;
    var copy = select.cloneNode(true);
    copy.querySelectorAll('option').forEach(function (o) { o.removeAttribute('selected'); });
    allOptions = copy.innerHTML;
  }

  function unfold(select) {
    if (otherGroup(select) || allOptions === null) return;
    var value = select.value;
    select.innerHTML = allOptions;
    select.value = value;
  }

  function fold(select) {
    var group = otherGroup(select);
    if (!group || showAll || select.value === NEW) return;
    if (select.selectedOptions[0] && group.contains(select.selectedOptions[0])) return;
    group.remove();
  }

  function serverBox(select) {
    return select.parentNode.querySelector('.new-player-name[data-for="' + select.name + '"]');
  }

  function newNameBox(select) {
    var box = serverBox(select);
    if (box) return box;
    // A row added by the page's own script: add the box it needs.
    box = document.createElement('span');
    box.className = 'new-player-name';
    box.dataset.for = select.name;
    var label = document.createElement('label');
    label.textContent = ' New player name: ';
    var input = document.createElement('input');
    input.type = 'text';
    input.name = select.name + '_new';
    var model = document.querySelector('.new-player-name input');  // same limit as the server's boxes
    input.maxLength = model ? model.maxLength : 100;
    input.autocomplete = 'off';
    label.appendChild(input);
    box.appendChild(label);
    select.insertAdjacentElement('afterend', box);
    return box;
  }

  function update(select) {
    var isNew = select.value === NEW;
    var box = newNameBox(select);
    box.hidden = !isNew;
    // A hidden box is not sent, so a name typed and then abandoned never becomes a player.
    box.querySelectorAll('input').forEach(function (input) { input.disabled = !isNew; });
    if (isNew) {
      unfold(select);
      select.value = NEW;
      var input = box.querySelector('input');
      if (input && !input.value) input.focus();
    }
  }

  function init(select) {
    if (select.dataset.pickerReady) return;
    select.dataset.pickerReady = '1';
    // Rows added by a page's "+ Add" button copy the first row's options, including its choice:
    // they start empty instead.
    if (!serverBox(select)) select.value = '';
    rememberAllOptions(select);
    if (!otherGroup(select)) unfold(select);  // a copied, already folded list
    fold(select);
    update(select);
    select.addEventListener('change', function () { update(select); });
  }

  function initAll(root) {
    root.querySelectorAll('select[data-player-picker]').forEach(init);
  }

  function showEveryone() {
    showAll = true;
    document.querySelectorAll('select[data-player-picker]').forEach(unfold);
    document.querySelectorAll('[data-show-all-players]').forEach(function (b) { b.hidden = true; });
  }

  function start() {
    initAll(document);
    document.querySelectorAll('[data-show-all-players]').forEach(function (button) {
      if (allOptions === null) { button.hidden = true; return; }  // nobody to add
      button.addEventListener('click', showEveryone);
    });
    new MutationObserver(function (changes) {
      changes.forEach(function (change) {
        change.addedNodes.forEach(function (node) {
          if (node.nodeType !== 1) return;
          if (node.matches('select[data-player-picker]')) init(node);
          else initAll(node);
        });
      });
    }).observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
