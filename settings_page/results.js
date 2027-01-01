// The Race results page: add and remove runner cards without reloading. Field names are name_0, race_0_... as
// results_form.apply_results reads them; a new card takes the lowest unused number.
const list = document.getElementById('runners');
const add = document.getElementById('add-runner');
const max = Number(add.dataset.max);
const cards = () => [...list.querySelectorAll(':scope > .runner')];
// A tab per runner, one card on show. Without this script every card shows, one under the next.
const tabs = document.createElement('div');
tabs.className = 'tabs';
list.before(tabs);
const label = card => card.querySelector('input[type=text]').value.trim().split(' ')[0] || 'New runner';
function pill(text, pressed, press) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = text;
  if (pressed !== null) button.setAttribute('aria-pressed', pressed);
  button.addEventListener('click', press);
  tabs.appendChild(button);
  return button;
}
function show(card) {
  tabs.textContent = '';
  cards().forEach(other => {
    other.hidden = other !== card;
    pill(label(other), other === card, () => show(other));
  });
  if (cards().length < max) pill('+', null, () => add.click()).setAttribute('aria-label', 'Add runner');
  try { sessionStorage.setItem('runner', card?.dataset.index ?? ''); } catch { /* private browsing */ }
}
const room = () => { add.disabled = cards().length >= max; };
add.addEventListener('click', () => {
  const used = new Set(cards().map(card => Number(card.dataset.index)));
  let n = 0;
  while (used.has(n)) n++;
  const card = document.getElementById('runner-template').content.firstElementChild.cloneNode(true);
  card.dataset.index = n;
  card.querySelectorAll('[name]').forEach(el => { el.name = el.name.replace('_N', '_' + n); });
  list.appendChild(card);
  show(card);
  card.querySelector('input[type=text]').focus();
  room();
});
list.addEventListener('change', e => {
  if (e.target.name.startsWith('remove_') && e.target.checked) { e.target.closest('.runner').remove(); room(); show(cards()[0]); }
});
// "Add a weekend": put its switches in the card, on, in date order. Without this script, Save adds it.
list.addEventListener('change', e => {
  if (e.target.tagName !== 'SELECT' || !e.target.value) return;
  const card = e.target.closest('.runner');
  const key = e.target.value;
  e.target.value = '';
  let weekend = card.querySelector(`.weekend[data-key="${key}"]`);
  if (!weekend) {
    const template = document.querySelector(`template[data-weekend="${key}"]`);
    weekend = template.content.firstElementChild.cloneNode(true);
    weekend.querySelectorAll('[name]').forEach(el => { el.name = el.name.replace('_N', '_' + card.dataset.index); });
    const later = [...card.querySelectorAll('.weekend')].find(other => other.dataset.start > weekend.dataset.start);
    card.querySelector('.weekends').insertBefore(weekend, later || card.querySelector('.add-weekend'));
  }
  weekend.querySelector('.weekend-on').checked = true;
});
// Remove takes a weekend off the card; Save then drops it. "Add a weekend" brings it back.
list.addEventListener('click', e => {
  const button = e.target.closest('.drop-weekend');
  if (!button) return;
  const card = button.closest('.runner');
  button.closest('.weekend').remove();
  card.querySelector('.add-weekend select').focus();
});
// The days' Save shows up once the number is changed.
const saveDays = document.querySelector('.save-days');
saveDays.hidden = true;
document.querySelector('[name=days]').addEventListener('input', () => { saveDays.hidden = false; });
// One info box at a time: opening one, or tapping elsewhere, closes the rest.
document.addEventListener('click', e => {
  document.querySelectorAll('.about[open]').forEach(d => { if (!d.contains(e.target)) d.open = false; });
});
// The toasts: tap one to close it. A plain "Saved." closes by itself.
const toasts = document.querySelector('.toasts');
toasts.addEventListener('click', e => e.target.closest('.notice')?.remove());
const only = toasts.children.length === 1 ? toasts.firstElementChild : null;
if (only && only.textContent.trim() === 'Saved.') setTimeout(() => only.remove(), 4000);
room();
document.querySelector('.add-row-runner').hidden = true;  // the + tab does it
// Back on the runner last looked at; one with a "Which one is you?" question comes first.
let last = null;
try { last = sessionStorage.getItem('runner'); } catch { /* private browsing */ }
show(cards().find(c => c.querySelector('.people')) || cards().find(c => c.dataset.index === last) || cards()[0]);
