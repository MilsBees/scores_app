// The player dropdown in the game forms (shared-004b part 3, reworked on the owner's request of
// 2026-12-11: everything happens inside the dropdown). See accounts/player_picker.py.
//
// Every <select data-player-picker> arrives with everyone in it, and it stays that way: it is the
// real form field (hidden), so the pages' own scripts can keep reading it and copying its options.
// This script draws a list of its own next to it that:
// - shows you and this game's recent players, then "＋ Show more players" and "＋ Add a new player";
// - "Show more players" keeps the list open, adds the "Other players" group at the end (briefly
//   highlighted, with a "5 more players added" line) and does so for every dropdown on the page;
// - "Add a new player" swaps the dropdown for a text field, with a ✕ to go back to the list.
// Rows added later by a page's own "+ Add" button are picked up automatically, as long as their
// <select> has the data-player-picker attribute. Without this script the plain dropdown is used.
(function () {
  'use strict';
  var NEW = 'new';
  var OTHERS = 'Other players';
  var PLACEHOLDER = 'Select a player';
  var showOthers = false;  // "Show more players" was chosen somewhere on this page
  var pickers = [];
  var uid = 0;

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function readOptions(select) {
    var recent = [], others = [];
    Array.prototype.forEach.call(select.options, function (option) {
      if (option.value === '' || option.value === NEW) return;
      var group = option.parentNode.tagName === 'OPTGROUP' ? option.parentNode.label : '';
      (group === OTHERS ? others : recent).push({ value: option.value, text: option.text });
    });
    return { recent: recent, others: others };
  }

  // The "New player name" box: the one the server drew, or a new one for rows added by a script.
  function nameInput(select) {
    var box = select.parentNode.querySelector('.new-player-name[data-for="' + select.name + '"]');
    var input = box && box.querySelector('input');
    if (input) {
      box.hidden = true;
      return { input: input, fromServer: true };
    }
    input = el('input');
    input.type = 'text';
    input.name = select.name + '_new';
    var model = document.querySelector('input[name$="_new"][maxlength]');
    input.maxLength = model ? model.maxLength : 100;
    return { input: input, fromServer: false };
  }

  function Picker(select) {
    this.select = select;
    this.id = 'pp-' + (++uid);
    var found = nameInput(select);
    // Rows added by a page's "+ Add" button copy the first row's options, including its choice:
    // they start empty instead.
    if (!found.fromServer) select.value = '';
    this.options = readOptions(select);
    this.build(found.input);
    var chosen = select.value;
    if (chosen && this.options.others.some(function (o) { return o.value === chosen; })) {
      showOthers = true;  // shown again after a refused save: the choice must be visible
    }
    if (chosen === NEW) this.toNewName(false); else this.showChoice();
  }

  Picker.prototype.build = function (input) {
    var self = this;
    var root = el('div', 'pp');
    var button = el('button', 'pp-button');
    button.type = 'button';
    button.setAttribute('aria-haspopup', 'listbox');
    button.setAttribute('aria-expanded', 'false');
    button.setAttribute('aria-controls', this.id);
    var label = el('span', 'pp-label');
    button.appendChild(label);
    button.appendChild(el('span', 'pp-arrow', '▾'));
    var panel = el('div', 'pp-panel');
    panel.id = this.id;
    panel.setAttribute('role', 'listbox');
    panel.hidden = true;

    var newRow = el('div', 'pp-new');
    newRow.hidden = true;
    input.className = 'pp-new-input';
    input.placeholder = "Type the new player's name";
    input.autocomplete = 'off';
    input.setAttribute('aria-label', 'New player name');
    input.disabled = true;  // only sent while the text field is shown
    var back = el('button', 'pp-back', '✕');
    back.type = 'button';
    back.title = 'Back to the list';
    back.setAttribute('aria-label', 'Back to the list');
    newRow.appendChild(input);
    newRow.appendChild(back);

    var error = el('div', 'pp-error', 'Pick a player');
    error.hidden = true;

    root.appendChild(button);
    root.appendChild(panel);
    root.appendChild(newRow);
    root.appendChild(error);
    this.select.classList.add('pp-native');
    this.select.insertAdjacentElement('afterend', root);
    Object.assign(this, { root: root, button: button, label: label, panel: panel,
                          newRow: newRow, input: input, error: error });

    button.addEventListener('click', function () { self.isOpen() ? self.close() : self.open(); });
    button.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); self.open(); }
    });
    panel.addEventListener('keydown', function (e) { self.onKey(e); });
    panel.addEventListener('click', function (e) {
      var item = e.target.closest('[role="option"]');
      if (item) self.choose(item);
    });
    back.addEventListener('click', function () { self.backToList(); });
    // The browser can't point at a hidden field, so a required dropdown says it here instead.
    this.select.addEventListener('invalid', function (e) {
      e.preventDefault();
      self.root.classList.add('pp-invalid');
      self.error.hidden = false;
      self.button.focus();
    });
    Array.prototype.forEach.call(this.select.labels || [], function (l) {
      l.addEventListener('click', function (e) { e.preventDefault(); self.focus(); });
    });
  };

  Picker.prototype.isOpen = function () { return !this.panel.hidden; };
  Picker.prototype.focus = function () { (this.newRow.hidden ? this.button : this.input).focus(); };

  Picker.prototype.item = function (value, text, className) {
    var item = el('div', 'pp-item' + (className ? ' ' + className : ''), text);
    item.setAttribute('role', 'option');
    item.tabIndex = -1;
    item.dataset.value = value;
    if (value === this.select.value) item.setAttribute('aria-selected', 'true');
    return item;
  };

  Picker.prototype.render = function (justAdded) {
    var self = this, panel = this.panel, o = this.options;
    panel.textContent = '';
    o.recent.forEach(function (p) { panel.appendChild(self.item(p.value, p.text)); });
    if (o.others.length && !showOthers) {
      panel.appendChild(this.item('more', '＋ Show more players (' + o.others.length + ')',
        'pp-action pp-first-action'));
    } else if (o.others.length) {
      var heading = el('div', 'pp-group', OTHERS);
      heading.setAttribute('role', 'presentation');
      panel.appendChild(heading);
      if (justAdded) {
        var note = el('div', 'pp-added', '✓ ' + o.others.length +
          (o.others.length === 1 ? ' more player added below' : ' more players added below'));
        note.setAttribute('role', 'status');
        panel.appendChild(note);
      }
      o.others.forEach(function (p) {
        panel.appendChild(self.item(p.value, p.text, justAdded ? 'pp-flash' : ''));
      });
    }
    panel.appendChild(this.item(NEW, '＋ Add a new player',
      'pp-action' + (o.others.length && !showOthers ? '' : ' pp-first-action')));
  };

  Picker.prototype.items = function () {
    return Array.prototype.slice.call(this.panel.querySelectorAll('[role="option"]'));
  };

  Picker.prototype.open = function () {
    pickers.forEach(function (p) { if (p !== this && p.isOpen()) p.close(false); }, this);
    this.render(false);
    this.panel.hidden = false;
    this.fitOnScreen();
    this.button.setAttribute('aria-expanded', 'true');
    this.panel.scrollIntoView({ block: 'nearest' });  // the whole list on screen, actions included
    var items = this.items();
    var current = items.filter(function (i) { return i.getAttribute('aria-selected'); })[0] || items[0];
    if (current) { current.focus({ preventScroll: true }); current.scrollIntoView({ block: 'nearest' }); }
  };

  // A list opened near the right edge (a phone, a right-hand column) opens leftwards instead.
  Picker.prototype.fitOnScreen = function () {
    this.panel.classList.remove('pp-panel-right');
    var box = this.panel.getBoundingClientRect();
    if (box.right > document.documentElement.clientWidth - 4) this.panel.classList.add('pp-panel-right');
  };

  Picker.prototype.close = function (keepFocus) {
    this.panel.hidden = true;
    this.button.setAttribute('aria-expanded', 'false');
    if (keepFocus !== false) this.button.focus();
  };

  Picker.prototype.choose = function (item) {
    var value = item.dataset.value;
    if (value === 'more') return this.showMore();
    if (value === NEW) { this.close(false); return this.toNewName(true); }
    this.setValue(value);
    this.close();
  };

  Picker.prototype.setValue = function (value) {
    this.select.value = value;
    this.select.dispatchEvent(new Event('change', { bubbles: true }));
    this.showChoice();
  };

  Picker.prototype.showChoice = function () {
    var option = this.select.selectedOptions[0];
    var picked = option && option.value && option.value !== NEW;
    this.label.textContent = picked ? option.text : PLACEHOLDER;
    this.button.classList.toggle('pp-empty', !picked);
    if (picked) { this.root.classList.remove('pp-invalid'); this.error.hidden = true; }
  };

  // "Show more players": everyone, in every dropdown on the page; this list stays open.
  Picker.prototype.showMore = function () {
    showOthers = true;
    this.render(true);
    var heading = this.panel.querySelector('.pp-group');
    var first = this.panel.querySelector('.pp-flash');
    this.fitOnScreen();
    this.panel.scrollIntoView({ block: 'nearest' });  // it just grew: keep it on screen
    if (heading) this.panel.scrollTop = heading.offsetTop - 8;  // the panel is the heading's offsetParent
    if (first) first.focus({ preventScroll: true });
  };

  Picker.prototype.toNewName = function (focus) {
    if (this.select.value !== NEW) {
      this.select.value = NEW;
      this.select.dispatchEvent(new Event('change', { bubbles: true }));
    }
    this.button.hidden = true;
    this.newRow.hidden = false;
    this.input.disabled = false;
    this.input.required = this.select.required;
    this.root.classList.remove('pp-invalid');
    this.error.hidden = true;
    if (focus) this.input.focus();
  };

  Picker.prototype.backToList = function () {
    this.input.value = '';
    // A hidden box is not sent, so a name typed and then abandoned never becomes a player.
    this.input.disabled = true;
    this.input.required = false;
    this.newRow.hidden = true;
    this.button.hidden = false;
    this.setValue('');
    this.button.focus();
  };

  Picker.prototype.onKey = function (e) {
    var items = this.items();
    var at = items.indexOf(document.activeElement);
    var go = function (i) { var t = items[Math.max(0, Math.min(items.length - 1, i))]; if (t) t.focus(); };
    if (e.key === 'ArrowDown') { e.preventDefault(); go(at + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); go(at - 1); }
    else if (e.key === 'Home') { e.preventDefault(); go(0); }
    else if (e.key === 'End') { e.preventDefault(); go(items.length - 1); }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); if (at >= 0) this.choose(items[at]); }
    else if (e.key === 'Escape') { e.preventDefault(); this.close(); }
    else if (e.key === 'Tab') { this.close(false); }
    else if (e.key.length === 1 && /\S/.test(e.key)) {
      // Jump to the next name starting with the typed letter.
      var letter = e.key.toLowerCase();
      for (var n = 1; n <= items.length; n++) {
        var candidate = items[(at + n) % items.length];
        if (!candidate.classList.contains('pp-action') &&
            candidate.textContent.trim().toLowerCase().charAt(0) === letter) { candidate.focus(); break; }
      }
    }
  };

  function init(select) {
    if (select.dataset.pickerReady) return;
    select.dataset.pickerReady = '1';
    pickers.push(new Picker(select));
  }

  function initAll(root) {
    root.querySelectorAll('select[data-player-picker]').forEach(init);
  }

  function start() {
    initAll(document);
    document.addEventListener('click', function (e) {
      // composedPath: the clicked item may already be replaced ("Show more players" redraws the list).
      var path = e.composedPath();
      pickers.forEach(function (p) { if (p.isOpen() && path.indexOf(p.root) < 0) p.close(false); });
    });
    new MutationObserver(function (changes) {
      changes.forEach(function (change) {
        change.addedNodes.forEach(function (node) {
          if (node.nodeType !== 1) return;
          if (node.matches('select[data-player-picker]')) init(node);
          else initAll(node);
        });
      });
      // Drop dropdowns whose row was removed from the page.
      pickers = pickers.filter(function (p) { return document.body.contains(p.select); });
    }).observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
