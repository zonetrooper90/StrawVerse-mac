'use strict';

const status = document.getElementById('status');
const titles = document.getElementById('titles');
const history = document.getElementById('history');
const refresh = document.getElementById('refresh');

function row(title, detail) {
  const item = document.createElement('li');
  const label = document.createElement('strong');
  const small = document.createElement('small');
  label.textContent = title;
  small.textContent = detail;
  item.append(label, small);
  return item;
}

function renderList(container, list, map) {
  if (!list.length) {
    container.replaceChildren(row('No entries available', 'The database returned no matching records.'));
    return;
  }
  container.replaceChildren(...list.map(map));
}

async function load() {
  refresh.disabled = true;
  status.textContent = 'Reading from the existing local database…';
  try {
    if (!window.gallerySnapshot || typeof window.gallerySnapshot.read !== 'function') {
      throw new Error('BRIDGE_UNAVAILABLE');
    }
    const answer = await window.gallerySnapshot.read(40);
    if (!answer || answer.ok !== true) throw new Error(answer?.code || 'READ_FAILED');
    if (answer.snapshot?.contract !== 'gallery.snapshot.v1') throw new Error('CONTRACT_MISMATCH');
    const { library, watchHistory } = answer.snapshot;
    if (!Array.isArray(library) || !Array.isArray(watchHistory)) throw new Error('INVALID_DATA');
    renderList(titles, library, item => row(item.title, [item.status, item.totalEpisodes != null ? item.totalEpisodes + ' episodes' : null].filter(Boolean).join(' · ')));
    renderList(history, watchHistory, item => row(item.title, 'Episode ' + item.episodeNumber + (item.completed ? ' · Watched' : ' · In progress')));
    status.textContent = library.length + ' catalogue items and ' + watchHistory.length + ' history entries. No changes were saved.';
  } catch (error) {
    titles.replaceChildren();
    history.replaceChildren();
    status.textContent = 'Read-only data is unavailable (' + String(error.message || 'READ_FAILED') + '). No changes were made.';
  } finally {
    refresh.disabled = false;
  }
}
refresh.addEventListener('click', load);
load();
