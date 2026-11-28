'use strict';

/**
 * Renderer-neutral Gallery v1 snapshot reader.
 *
 * Deliberately has no transport, network listener, startup hooks, filesystem
 * access, player actions or database writes. A trusted host owns authentication,
 * permissions and lifecycle before exposing this contract to any renderer.
 */
const CONTRACT_VERSION = 'gallery.snapshot.v1';
const DEFAULT_LIMIT = 40;
const MAX_LIMIT = 100;

// Only prepared, static SELECT statements. In particular, do NOT call
// getAllMetadata(): its normal maintenance path can delete missing-folder rows.
const CATALOG_SQL = `
SELECT a.id, a.title, a.status, a.provider, a.description,
       a.image_url, a.MalID AS mal_id,
       ml.totalEpisodes AS total_episodes, ml.watched AS watched_episodes
  FROM Anime AS a
  LEFT JOIN MyAnimeList AS ml ON ml.id = a.MalID
 WHERE a.id IS NOT NULL AND TRIM(COALESCE(a.title, '')) <> ''
 ORDER BY a.last_updated DESC, a.id ASC
 LIMIT ?`;

const HISTORY_SQL = `
SELECT w.id, w.anime_id AS media_id, w.anime_title AS title,
       w.episode_number, w.current_time, w.duration,
       w.is_completed, w.last_watched, w.sub_dub,
       a.provider
  FROM WatchHistory AS w
  LEFT JOIN Anime AS a ON a.id = w.anime_id
 WHERE (w.hidden IS NULL OR w.hidden = 0)
 ORDER BY w.last_watched DESC, w.id DESC
 LIMIT ?`;

function boundedLimit(limit) {
  if (limit === undefined) return DEFAULT_LIMIT;
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > MAX_LIMIT) {
    throw new RangeError(`limit must be an integer from 1 to ${MAX_LIMIT}`);
  }
  return limit;
}

function cleanText(value, maxLength = 400) {
  if (typeof value !== 'string') return '';
  return value.trim().slice(0, maxLength);
}

function positiveNumber(value) {
  const n = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(n) && n > 0 ? n : null;
}

function nonNegativeNumber(value) {
  const n = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(n) && n >= 0 ? n : null;
}

function safePosterUrl(value) {
  if (typeof value !== 'string' || value.length > 2048) return null;
  try {
    const parsed = new URL(value);
    // Do not leak local file paths, cookie headers, or custom schemes.
    if (!['https:', 'http:'].includes(parsed.protocol)) return null;
    if (parsed.username || parsed.password) return null;
    return parsed.href;
  } catch {
    return null;
  }
}

function catalogItem(row) {
  if (!row || typeof row.id !== 'string' || !row.id.trim()) return null;
  const title = cleanText(row.title, 300);
  if (!title) return null;
  return {
    id: row.id,
    title,
    status: cleanText(row.status, 70) || null,
    provider: cleanText(row.provider, 100) || null,
    description: cleanText(row.description, 2500) || null,
    posterUrl: safePosterUrl(row.image_url),
    malId: cleanText(row.mal_id, 100) || null,
    totalEpisodes: nonNegativeNumber(row.total_episodes),
    watchedEpisodes: nonNegativeNumber(row.watched_episodes),
  };
}

function watchEvent(row) {
  if (!row || !Number.isSafeInteger(row.id) || row.id < 1) return null;
  const mediaId = cleanText(row.media_id, 400);
  const title = cleanText(row.title, 300);
  if (!mediaId || !title) return null;
  const episodeNumber = positiveNumber(row.episode_number);
  if (episodeNumber === null) return null;
  const duration = nonNegativeNumber(row.duration);
  const rawTime = nonNegativeNumber(row.current_time);
  return {
    id: row.id,
    mediaId,
    title,
    episodeNumber,
    currentSeconds: rawTime === null ? 0 : (duration === null ? rawTime : Math.min(rawTime, duration)),
    durationSeconds: duration,
    completed: row.is_completed === 1 || row.is_completed === true,
    lastWatched: cleanText(row.last_watched, 80) || null,
    audio: ['sub', 'dub'].includes(row.sub_dub) ? row.sub_dub : null,
    provider: cleanText(row.provider, 100) || null,
  };
}

function readSnapshot(db, { limit } = {}) {
  if (!db || typeof db.prepare !== 'function') {
    throw new TypeError('An initialized read-capable SQLite database is required');
  }
  const bounded = boundedLimit(limit);
  // .all is the synchronous desktop DatabaseSync interface, not a mutating
  // helper. This contract does not initialize or migrate databases.
  const titles = db.prepare(CATALOG_SQL).all(bounded);
  const watch = db.prepare(HISTORY_SQL).all(bounded);
  if (!Array.isArray(titles) || !Array.isArray(watch)) {
    throw new TypeError('Unexpected SQLite result');
  }
  return {
    contract: CONTRACT_VERSION,
    library: titles.map(catalogItem).filter(Boolean),
    watchHistory: watch.map(watchEvent).filter(Boolean),
  };
}

module.exports = {
  CONTRACT_VERSION,
  CATALOG_SQL,
  HISTORY_SQL,
  boundedLimit,
  catalogItem,
  watchEvent,
  readSnapshot,
};
