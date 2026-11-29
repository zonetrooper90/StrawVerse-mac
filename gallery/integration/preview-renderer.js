'use strict';
// Developer-only trusted-frame IPC; data is always inserted as text, never HTML.
const status = document.getElementById('status');
const titles = document.getElementById('titles');
const history = document.getElementById('history');
const refresh = document.getElementById('refresh');
const titleCount = document.getElementById('title-count');
const historyCount = document.getElementById('history-count');

function el(tag, value, className) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (value !== undefined && value !== null) node.textContent = String(value);
  return node;
}
function row(title, subline, note, progress) {
  const item = el('li');
  item.append(el('strong', title), el('small', subline || 'Details unavailable'));
  if (note) item.append(el('div', note, 'detail'));
  if (progress && Number.isFinite(progress.value) && Number.isFinite(progress.max) && progress.max > 0) {
    const meter = el('progress');
    meter.max = progress.max;
    meter.value = Math.max(0, Math.min(progress.value, progress.max));
    meter.setAttribute('aria-label', progress.label);
    item.append(meter);
  }
  return item;
}
function catalogueRow(item) {
  const total = item.totalEpisodes;
  const watched = item.watchedEpisodes;
  const progress = Number.isFinite(total) && total > 0 && Number.isFinite(watched)
    ? {value: watched, max: total, label: 'Watched ' + watched + ' of ' + total + ' episodes'} : null;
  const episodeLabel = Number.isFinite(total) ? total + ' total episodes' : 'Episode count unknown';
  const note = Number.isFinite(watched) ? watched + ' watched · ' + episodeLabel : episodeLabel;
  return row(item.title, [item.status, item.provider].filter(Boolean).join(' · '), note, progress);
}
function historyRow(item) {
  const episode = 'Episode ' + item.episodeNumber;
  const subline = [episode, item.completed ? 'Watched' : 'In progress',
    item.audio ? item.audio.toUpperCase() : null].filter(Boolean).join(' · ');
  const seconds = Number.isFinite(item.currentSeconds) ? Math.floor(item.currentSeconds) : 0;
  const duration = item.durationSeconds;
  const note = Number.isFinite(duration) && duration > 0
    ? seconds + ' / ' + Math.floor(duration) + ' seconds' : 'Playback duration unavailable';
  const progress = Number.isFinite(duration) && duration > 0
    ? {value: seconds, max: duration, label: 'Playback progress for ' + episode} : null;
  return row(item.title, subline, note, progress);
}
function renderList(container, list, map) {
  container.replaceChildren(...(list.length ? list.map(map)
    : [row('No entries available', 'The database returned no matching records.')]));
}
async function load() {
  refresh.disabled = true;
  status.textContent = 'Reading from the existing local database…';
  try {
    if (!window.gallerySnapshot || typeof window.gallerySnapshot.read !== 'function') throw Error('BRIDGE_UNAVAILABLE');
    const answer = await window.gallerySnapshot.read(40);
    if (!answer || answer.ok !== true) throw Error(answer?.code || 'READ_FAILED');
    if (answer.snapshot?.contract !== 'gallery.snapshot.v1') throw Error('CONTRACT_MISMATCH');
    const {library, watchHistory} = answer.snapshot;
    if (!Array.isArray(library) || !Array.isArray(watchHistory)) throw Error('INVALID_DATA');
    renderList(titles, library, catalogueRow);
    renderList(history, watchHistory, historyRow);
    titleCount.textContent = library.length + ' titles';
    historyCount.textContent = watchHistory.length + ' entries';
    status.textContent = library.length + ' catalogue items and ' + watchHistory.length + ' history entries. No changes were saved.';
  } catch (error) {
    titles.replaceChildren();
    history.replaceChildren();
    titleCount.textContent = 'Unavailable';
    historyCount.textContent = 'Unavailable';
    status.textContent = 'Read-only data is unavailable (' + String(error.message || 'READ_FAILED') + '). No changes were made.';
  } finally { refresh.disabled = false; }
}
refresh.addEventListener('click', load);
load();
