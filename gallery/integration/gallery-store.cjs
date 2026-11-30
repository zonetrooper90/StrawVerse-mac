'use strict';

/**
 * Gallery-owned, renderer-independent SQLite v1 foundation.
 * This module never opens StrawVerse's tables, directory or startup code.
 * A future Gallery Electron host must supply its own app.getPath('userData').
 *
 * Initial Stage A deliberately exposes no renderer-side write operations,
 * migrations, provider discovery, network, import or playback.
 */
const fs = require('node:fs');
const path = require('node:path');
const { DatabaseSync } = require('node:sqlite');
const {
  CONTRACT_VERSION, boundedLimit, catalogItem, watchEvent,
} = require('./snapshot.cjs');

const DB_FILE = 'gallery.sqlite';
const SCHEMA_VERSION = 1;
const CREATE_SCHEMA = `
BEGIN IMMEDIATE;
CREATE TABLE gallery_media (
  id TEXT PRIMARY KEY NOT NULL,
  title TEXT NOT NULL CHECK (LENGTH(TRIM(title)) > 0),
  status TEXT, provider TEXT, description TEXT, poster_url TEXT,
  total_episodes INTEGER, watched_episodes INTEGER,
  updated_at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE gallery_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  media_id TEXT NOT NULL REFERENCES gallery_media(id),
  episode_number REAL NOT NULL,
  current_seconds REAL NOT NULL DEFAULT 0,
  duration_seconds REAL,
  completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
  last_watched TEXT, audio TEXT,
  hidden INTEGER NOT NULL DEFAULT 0 CHECK (hidden IN (0, 1))
);
PRAGMA user_version = 1;
COMMIT;
`;

const MEDIA_SELECT = `
SELECT id, title, status, provider, description,
       poster_url AS image_url, NULL AS mal_id,
       total_episodes, watched_episodes
  FROM gallery_media
 ORDER BY updated_at DESC, id ASC LIMIT ?`;

const HISTORY_SELECT = `
SELECT h.id, h.media_id, m.title, h.episode_number,
       h.current_seconds AS current_time,
       h.duration_seconds AS duration, h.completed AS is_completed,
       h.last_watched, h.audio AS sub_dub, m.provider
  FROM gallery_history AS h
  JOIN gallery_media AS m ON m.id = h.media_id
 WHERE h.hidden = 0
 ORDER BY h.last_watched DESC, h.id DESC LIMIT ?`;

function galleryDatabasePath(dataDir) {
  if (typeof dataDir !== 'string' || !path.isAbsolute(dataDir) ||
      dataDir.includes('\0')) {
    throw new TypeError('An absolute Gallery-owned data directory is required');
  }
  return path.join(dataDir, DB_FILE);
}

function checkDirectory(dataDir, create) {
  if (create && !fs.existsSync(dataDir)) {
    fs.mkdirSync(dataDir, { recursive: true, mode: 0o700 });
  }
  const stat = fs.lstatSync(dataDir);
  if (!stat.isDirectory() || stat.isSymbolicLink()) {
    throw new Error('INVALID_GALLERY_DATA_DIRECTORY');
  }
}

function checkDatabaseFile(file) {
  const stat = fs.lstatSync(file);
  if (!stat.isFile() || stat.isSymbolicLink()) {
    throw new Error('INVALID_GALLERY_DATABASE');
  }
}

function verifySchema(db) {
  const version = db.prepare('PRAGMA user_version').get().user_version;
  if (version !== SCHEMA_VERSION) throw new Error('UNSUPPORTED_GALLERY_SCHEMA');
  // Explicitly check both tables/columns before declaring this store usable.
  db.prepare(MEDIA_SELECT).all(1);
  db.prepare(HISTORY_SELECT).all(1);
}

/**
 * Create the schema ONLY when a new, exclusively created gallery.sqlite is
 * absent. An existing database is opened read-only for validation, never
 * migrated or silently repaired. The caller must pass Gallery's own data dir.
 */
function initializeGalleryStore(dataDir) {
  const file = galleryDatabasePath(dataDir);
  checkDirectory(dataDir, true);
  let fresh = false;
  try {
    const fd = fs.openSync(file, 'wx', 0o600);
    fs.closeSync(fd);
    fresh = true;
  } catch (error) {
    if (error.code !== 'EEXIST') throw error;
  }
  let db;
  try {
    checkDatabaseFile(file);
    db = new DatabaseSync(file, {
      readOnly: !fresh, allowExtension: false, defensive: true,
    });
    if (fresh) db.exec(CREATE_SCHEMA);
    verifySchema(db);
    return file;
  } catch (error) {
    if (fresh) {
      try { fs.rmSync(file, { force: true }); } catch {}
    }
    throw error;
  } finally {
    try { db?.close(); } catch {}
  }
}

/**
 * Reads only the explicit Gallery-owned schema. No database or directory is
 * created here. Invalid limits fail before SQLite is opened; source tables
 * and the old app's paths are not consulted.
 */
function readGallerySnapshot(dataDir, { limit } = {}) {
  const bounded = boundedLimit(limit);
  const file = galleryDatabasePath(dataDir);
  checkDirectory(dataDir, false);
  checkDatabaseFile(file);
  const db = new DatabaseSync(file, {
    readOnly: true, allowExtension: false, defensive: true,
  });
  try {
    verifySchema(db);
    const library = db.prepare(MEDIA_SELECT).all(bounded)
      .map(catalogItem).filter(Boolean);
    const watchHistory = db.prepare(HISTORY_SELECT).all(bounded)
      .map(watchEvent).filter(Boolean);
    return { contract: CONTRACT_VERSION, library, watchHistory };
  } finally {
    db.close();
  }
}

module.exports = {
  DB_FILE, SCHEMA_VERSION, MEDIA_SELECT, HISTORY_SELECT,
  galleryDatabasePath, initializeGalleryStore, readGallerySnapshot,
};
