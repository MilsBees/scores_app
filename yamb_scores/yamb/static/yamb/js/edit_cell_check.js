// Edit scoresheet page: say what's wrong with a cell right under its row (owner review of yamb-002).
// Same rules as YambScoresheetForm in forms.py, which checks them again when saving.
(function () {
  'use strict';
  const form = document.getElementById('edit-scoresheet-form');
  if (!form) return;

  const ROWS = ['1', '2', '3', '4', '5', '6', 'h', 'l', 'fh', 'c', 's', 'p'];
  const COLUMNS = { down: '↓', up: '↑', l: 'L', s: 'S' };
  const HIGHEST = { 1: 5, 2: 5, 3: 5, 4: 5, 5: 5, 6: 5, h: 30, l: 30 };
  const FIXED = { fh: 40, c: 60, s: 80, p: 100 };

  const cell = (row, column) => form.querySelector(`[name="row_${row}_${column}"]`);

  // null when empty, NaN when it isn't a whole number
  function number(input) {
    const text = input.value.trim();
    if (text === '') return null;
    return /^[+-]?\d+$/.test(text) ? Number(text) : NaN;
  }

  function problem(row, column) {
    const value = number(cell(row, column));
    if (value === null) return '';
    const where = `${COLUMNS[column]} column`;
    if (Number.isNaN(value)) return `${where}: must be a whole number`;
    if (row in FIXED && value !== 0 && value !== FIXED[row]) {
      return `${where}: must be 0 or ${FIXED[row]}, not ${value}`;
    }
    if (row in HIGHEST && (value < 0 || value > HIGHEST[row])) {
      return `${where}: must be 0 to ${HIGHEST[row]}, not ${value}`;
    }
    if (row === 'h') {
      const low = number(cell('l', column));
      if (low !== null && value <= low && !(value === 0 && low === 0)) {
        return `${where}: H (${value}) must be higher than L (${low})`;
      }
    }
    return '';
  }
  window.yambCellProblem = problem;  // the page's totals skip rows with a wrong value

  function checkRow(row) {
    const tableRow = cell(row, 'down').closest('tr');
    const next = tableRow.nextElementSibling;
    if (next && next.classList.contains('wrong-cell-row')) next.remove();

    const problems = [];
    Object.keys(COLUMNS).forEach((column) => {
      const text = problem(row, column);
      cell(row, column).classList.toggle('wrong-cell', Boolean(text));
      if (text) problems.push(text);
    });
    if (!problems.length) return;

    const reason = document.createElement('tr');
    reason.className = 'wrong-cell-row';
    const box = reason.insertCell();
    box.colSpan = 6;
    box.className = 'wrong-cell-reason';
    box.setAttribute('role', 'alert');
    box.textContent = `Row ${row.toUpperCase()}, ${problems.join('; ')}`;
    tableRow.after(reason);
  }

  form.addEventListener('change', (e) => {
    const match = /^row_([a-z0-9]+)_(down|up|l|s)$/.exec(e.target.name || '');
    if (!match) return;
    checkRow(match[1]);
    if (match[1] === 'l') checkRow('h');  // H must be higher than L
  });
  // While correcting a wrong cell, update the message at once. If it only vanished on leaving the
  // cell, the page would shift under a click on Save and the click would miss the button.
  form.addEventListener('input', (e) => {
    if (form.querySelector('.wrong-cell') && /^row_/.test(e.target.name || '')) {
      ROWS.filter((row) => cell(row, 'down').closest('tr').querySelector('.wrong-cell')).forEach(checkRow);
    }
  });
  form.addEventListener('submit', (e) => {
    ROWS.forEach(checkRow);
    const wrong = form.querySelector('.wrong-cell');
    if (!wrong) return;
    e.preventDefault();
    wrong.focus({ preventScroll: true });
    wrong.scrollIntoView({ block: 'center' });
  });
  ROWS.forEach(checkRow);  // also after the server refused a save
})();
