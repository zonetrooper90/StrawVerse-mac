'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {
  CONTRACT_VERSION, CATALOG_SQL, HISTORY_SQL, boundedLimit,
  catalogItem, watchEvent, readSnapshot,
} = require('./snapshot.cjs');

function fakeDb(catalogRows, historyRows) {
  const queries = [];
  return {
    queries,
    prepare(sql) {
      queries.push(sql);
      assert.match(sql, /^\s*SELECT\b/);
      assert.doesNotMatch(sql, /\b(?:UPDATE|DELETE|INSERT|REPLACE|DROP|ALTER|ATTACH|PRAGMA)\b/i);
      return { all(limit) {
        assert(Number.isSafeInteger(limit));
        return sql === CATALOG_SQL ? catalogRows.slice(0, limit) : historyRows.slice(0, limit);
      } };
    },
  };
}

test('v1 provides stable, renderer-neutral fields using only static SELECT queries', () => {
  const db = fakeDb([
    {id:'anime:1', title:'  Starfall ', image_url:'https://example.test/cover.png', total_episodes:12, watched_episodes:3}
  ], [
    {id:6, media_id:'anime:1', title:'Starfall', episode_number:1, duration:300, current_time:90, is_completed:0, sub_dub:'sub'}
  ]);
  const result = readSnapshot(db);
  assert.equal(result.contract, CONTRACT_VERSION);
  assert.equal(result.library[0].title, 'Starfall');
  assert.equal(result.library[0].posterUrl, 'https://example.test/cover.png');
  assert.equal(result.watchHistory[0].currentSeconds, 90);
  assert.deepEqual(db.queries, [CATALOG_SQL, HISTORY_SQL]);
});

test('hidden watch-history is filtered by the query rather than renderer state', () => {
  assert.match(HISTORY_SQL, /hidden IS NULL OR w\.hidden = 0/);
  assert.doesNotMatch(HISTORY_SQL, /ReadHistory/);
});

test('does not call legacy local-library metadata maintenance', () => {
  const db = fakeDb([], []);
  assert.deepEqual(readSnapshot(db), {contract:CONTRACT_VERSION, library:[], watchHistory:[]});
  assert.equal(db.queries.length, 2);
});

test('rejects invalid limits before database access', () => {
  const db = {prepare(){throw new Error('must not reach DB')}};
  for (const limit of [0, -1, 101, 2.5, '20', NaN, Infinity, null]) {
    assert.throws(() => readSnapshot(db, {limit}), RangeError);
  }
  assert.equal(boundedLimit(undefined), 40);
  assert.equal(boundedLimit(100), 100);
});

test('does not admit invalid identity or missing title', () => {
  assert.equal(catalogItem({id:'',title:'Title'}), null);
  assert.equal(catalogItem({id:'id',title:'  '}), null);
  assert.equal(watchEvent({id:0,media_id:'id',title:'title',episode_number:1}), null);
  assert.equal(watchEvent({id:1,media_id:'id',title:'title',episode_number:0}), null);
});

test('poster URLs accept only noncredentialed HTTP(S) and never local file schemes', () => {
  for (const url of ['file:///private/cover.jpg','javascript:alert(1)','data:text/plain,x','https://user:pass@host.test/a','/relative.jpg']) {
    assert.equal(catalogItem({id:'x',title:'A',image_url:url}).posterUrl, null);
  }
});

test('handles corrupted numeric fields without NaN or invalid progress', () => {
  const v=watchEvent({id:2,media_id:'id',title:'A',episode_number:'1.5',duration:40,current_time:99,is_completed:1,sub_dub:'unknown'});
  assert.equal(v.currentSeconds,40);
  assert.equal(v.episodeNumber,1.5);
  assert.equal(v.audio,null);
  assert.equal(watchEvent({id:3,media_id:'id',title:'A',episode_number:'NaN'}), null);
});

test('no transport, network, filesystem or write side effects', () => {
  assert.throws(() => readSnapshot(null), TypeError);
  assert.doesNotMatch(CATALOG_SQL + HISTORY_SQL, /\b(?:DELETE|UPDATE|INSERT|REPLACE|ATTACH|PRAGMA)\b/i);
});

test('works against actual SQLite and leaves real data unchanged', () => {
  const { DatabaseSync } = require('node:sqlite');
  const db = new DatabaseSync(':memory:');
  try {
    db.exec(`
      CREATE TABLE Anime (id TEXT PRIMARY KEY, title TEXT, status TEXT, provider TEXT,
        description TEXT, image_url TEXT, MalID TEXT, last_updated DATE);
      CREATE TABLE MyAnimeList (id TEXT PRIMARY KEY, totalEpisodes INTEGER, watched INTEGER);
      CREATE TABLE WatchHistory (id INTEGER PRIMARY KEY, anime_id TEXT, anime_title TEXT,
        episode_number NUMERIC, current_time REAL, duration REAL, is_completed INTEGER,
        last_watched TEXT, sub_dub TEXT, hidden INTEGER);
      INSERT INTO Anime VALUES ('example:1', 'A Real Title', 'Ongoing', 'local', 'Example',
        'https://example.test/cover.png', 'mal:1', '2026-11-28');
      INSERT INTO MyAnimeList VALUES ('mal:1', 24, 5);
      INSERT INTO WatchHistory VALUES
        (11, 'example:1', 'A Real Title', 2, 55.0, 100.0, 0, '2026-11-28', 'sub', 0),
        (12, 'example:1', 'A Real Title', 3, 10.0, 100.0, 0, '2026-11-28', 'sub', 1);
    `);
    const before = db.prepare('SELECT COUNT(*) AS c FROM WatchHistory').get().c;
    const snapshot = readSnapshot(db);
    assert.equal(snapshot.library.length, 1);
    assert.equal(snapshot.library[0].totalEpisodes, 24);
    assert.equal(snapshot.watchHistory.length, 1);
    assert.equal(snapshot.watchHistory[0].id, 11);
    assert.equal(db.prepare('SELECT COUNT(*) AS c FROM WatchHistory').get().c, before);
  } finally { db.close(); }
});


test('upstream 12.x separate Movies tables preserve the v1 Anime-only read contract', () => {
  // Faithful SELECT-column fixture derived from upstream StrawVerse's
  // backend/utils/db.js at ab18b9f6b94c6d4b7d5edca7ef1c66f21a1e4564.
  // Never connect to a user's database or execute upstream migrations.
  const { DatabaseSync } = require('node:sqlite');
  const db = new DatabaseSync(':memory:');
  try {
    db.exec(`
      CREATE TABLE Anime (
        id TEXT PRIMARY KEY, folder_name TEXT, title TEXT, type TEXT,
        provider TEXT, description TEXT, status TEXT, genres TEXT,
        aired TEXT, image_url TEXT, last_updated DATE, MalID TEXT, CustomTag TEXT
      );
      CREATE TABLE MyAnimeList (
        id TEXT UNIQUE, title TEXT, image TEXT, totalEpisodes INTEGER,
        lastEpisode INTEGER, watched INTEGER, status TEXT, sortOrder INTEGER,
        updated_at TEXT, NextEpisodeIn TEXT
      );
      CREATE TABLE WatchHistory (
        id INTEGER PRIMARY KEY AUTOINCREMENT, anime_id TEXT, anime_title TEXT,
        episode_number NUMERIC, current_time REAL, duration REAL, time_spent REAL,
        is_completed INTEGER, last_watched TEXT, completed_at TEXT,
        hidden INTEGER DEFAULT 0, sub_dub TEXT
      );
      CREATE TABLE Movies (
        id TEXT PRIMARY KEY, folder_name TEXT, title TEXT, type TEXT,
        provider TEXT, description TEXT, status TEXT, genres TEXT,
        aired TEXT, image_url TEXT, last_updated DATE, CustomTag TEXT,
        episodes_json TEXT
      );
      CREATE TABLE SeriesMovieWatchHistory (
        id INTEGER PRIMARY KEY AUTOINCREMENT, movie_id TEXT, title TEXT,
        episode_number NUMERIC, season INTEGER DEFAULT 1, current_time REAL,
        duration REAL, time_spent REAL, is_completed INTEGER,
        last_watched TEXT, completed_at TEXT, hidden INTEGER DEFAULT 0,
        sub_dub TEXT
      );
      INSERT INTO Anime (id, title, type, provider, description, status,
                         image_url, last_updated, MalID)
        VALUES ('anime:1', 'A v12 Anime', 'Anime', 'fixture',
                'Synthetic title', 'Ongoing', 'https://example.test/a.jpg',
                '2026-11-28', 'mal:1');
      INSERT INTO MyAnimeList (id, totalEpisodes, watched)
        VALUES ('mal:1', 13, 4);
      INSERT INTO WatchHistory (id, anime_id, anime_title, episode_number,
                                current_time, duration, is_completed, last_watched,
                                hidden, sub_dub)
        VALUES (11, 'anime:1', 'A v12 Anime', 4, 33, 99, 0,
                '2026-11-28T13:00:00Z', 0, 'sub'),
               (12, 'anime:1', 'A v12 Anime', 5, 11, 99, 0,
                '2026-11-28T14:00:00Z', 1, 'sub');
      INSERT INTO Movies (id, title, type, provider)
        VALUES ('movie:1', 'A v12 Movie', 'Movies', 'fixture');
      INSERT INTO SeriesMovieWatchHistory (id, movie_id, title,
                                           episode_number, season, current_time,
                                           duration, is_completed, last_watched,
                                           hidden)
        VALUES (21, 'movie:1', 'A v12 Movie', 1, 1, 10, 100, 0,
                '2026-11-28T15:00:00Z', 0);
    `);
    const countsBefore = ['Anime', 'WatchHistory', 'Movies', 'SeriesMovieWatchHistory']
      .map(table => db.prepare('SELECT COUNT(*) AS c FROM ' + table).get().c);
    // A read-only connection setting catches any accidental write to these fixtures.
    db.exec('PRAGMA query_only = ON');
    const result = readSnapshot(db, {limit: 40});
    assert.equal(result.contract, 'gallery.snapshot.v1');
    assert.equal(result.library.length, 1);
    assert.deepEqual(result.library.map(x => x.id), ['anime:1']);
    assert.equal(result.library[0].totalEpisodes, 13);
    assert.equal(result.library[0].watchedEpisodes, 4);
    assert.deepEqual(result.watchHistory.map(x => x.id), [11]);
    assert.equal(result.watchHistory[0].mediaId, 'anime:1');
    assert.equal(result.watchHistory[0].currentSeconds, 33);
    // This contract is deliberately Anime-only: no movie entries are relabeled.
    assert.equal(JSON.stringify(result).includes('movie:1'), false);
    assert.equal(JSON.stringify(result).includes('A v12 Movie'), false);
    const countsAfter = ['Anime', 'WatchHistory', 'Movies', 'SeriesMovieWatchHistory']
      .map(table => db.prepare('SELECT COUNT(*) AS c FROM ' + table).get().c);
    assert.deepEqual(countsAfter, countsBefore);
  } finally { db.close(); }
});

test('missing upstream-compatible Anime tables fail closed without creating a schema', () => {
  const { DatabaseSync } = require('node:sqlite');
  const db = new DatabaseSync(':memory:');
  try {
    db.exec('CREATE TABLE Movies (id TEXT PRIMARY KEY, title TEXT)');
    db.exec("INSERT INTO Movies VALUES ('movie:orphan', 'Only a movie')");
    db.exec('PRAGMA query_only = ON');
    assert.throws(() => readSnapshot(db), /no such table: Anime/);
    const tables = db.prepare("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
      .all().map(row => row.name);
    assert.deepEqual(tables, ['Movies']);
  } finally { db.close(); }
});


const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { DatabaseSync: OwnedDatabaseSync } = require('node:sqlite');
const {
  DB_FILE, galleryDatabasePath,
  initializeGalleryStore, readGallerySnapshot,
} = require('./gallery-store.cjs');

function freshGalleryFixture(t) {
  const dataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'gallery-owned-test-'));
  t.after(() => fs.rmSync(dataDir, { recursive: true, force: true }));
  return dataDir;
}

test('standalone Gallery initializes only its own empty schema, no demo titles', t => {
  const dataDir = freshGalleryFixture(t);
  const file = initializeGalleryStore(dataDir);
  assert.equal(file, path.join(dataDir, DB_FILE));
  assert.deepEqual(readGallerySnapshot(dataDir), {
    contract: 'gallery.snapshot.v1', library: [], watchHistory: [],
  });
  assert.equal(initializeGalleryStore(dataDir), file);
  const db = new OwnedDatabaseSync(file, { readOnly: true });
  try {
    assert.equal(db.prepare('PRAGMA user_version').get().user_version, 1);
    assert.deepEqual(db.prepare("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").all().map(row => row.name),
      ['gallery_history', 'gallery_media']);
  } finally { db.close(); }
});

test('standalone Gallery v1 has durable media identity, visible history only, and bounded progress', t => {
  const dataDir = freshGalleryFixture(t);
  const file = initializeGalleryStore(dataDir);
  const db = new OwnedDatabaseSync(file);
  try {
    db.exec(`
      INSERT INTO gallery_media (id,title,status,provider,total_episodes,watched_episodes,updated_at)
      VALUES ('gallery:1','Independent Title','watching','local',12,3,'2026-11-30');
      INSERT INTO gallery_history (id,media_id,episode_number,current_seconds,duration_seconds,completed,last_watched,audio,hidden)
      VALUES (101,'gallery:1',3,90,120,0,'2026-11-30T12:00:00Z','sub',0),
             (102,'gallery:1',4,22,120,0,'2026-11-30T13:00:00Z','sub',1);
    `);
  } finally { db.close(); }
  for (let restart = 0; restart < 2; restart++) {
    const snapshot = readGallerySnapshot(dataDir, { limit: 40 });
    assert.equal(snapshot.contract, CONTRACT_VERSION);
    assert.deepEqual(snapshot.library.map(x => x.id), ['gallery:1']);
    assert.equal(snapshot.library[0].totalEpisodes, 12);
    assert.deepEqual(snapshot.watchHistory.map(x => x.id), [101]);
    assert.equal(snapshot.watchHistory[0].mediaId, 'gallery:1');
    assert.equal(snapshot.watchHistory[0].currentSeconds, 90);
    assert.equal(initializeGalleryStore(dataDir), file);
  }
  assert.equal(readGallerySnapshot(dataDir, { limit: 1 }).watchHistory.length, 1);
});

test('standalone reads do not create or alter any missing, incompatible or corrupt database', t => {
  const dataDir = freshGalleryFixture(t);
  const file = galleryDatabasePath(dataDir);
  assert.throws(() => readGallerySnapshot(dataDir));
  assert.equal(fs.existsSync(file), false);
  for (const limit of [0, -1, 101, '10', null, 2.5]) {
    assert.throws(() => readGallerySnapshot(dataDir, { limit }), RangeError);
  }
  fs.writeFileSync(file, 'not a gallery database');
  const before = fs.readFileSync(file);
  assert.throws(() => initializeGalleryStore(dataDir));
  assert.throws(() => readGallerySnapshot(dataDir));
  assert.deepEqual(fs.readFileSync(file), before);
});

test('standalone denies symlinked data locations and database files', t => {
  const dataDir = freshGalleryFixture(t);
  const linkDir = dataDir + '-symlink';
  t.after(() => fs.rmSync(linkDir, { force: true }));
  fs.symlinkSync(dataDir, linkDir);
  assert.throws(() => initializeGalleryStore(linkDir), /INVALID_GALLERY_DATA_DIRECTORY/);
  const file = galleryDatabasePath(dataDir);
  const other = path.join(dataDir, 'other.sqlite');
  fs.writeFileSync(other, 'irrelevant');
  fs.symlinkSync(other, file);
  assert.throws(() => initializeGalleryStore(dataDir), /INVALID_GALLERY_DATABASE/);
  assert.throws(() => readGallerySnapshot(dataDir), /INVALID_GALLERY_DATABASE/);
});

test('standalone snapshot contract rejects a foreign upstream schema instead of migrating it', t => {
  const dataDir = freshGalleryFixture(t);
  const file = galleryDatabasePath(dataDir);
  const foreign = new OwnedDatabaseSync(file);
  foreign.exec("CREATE TABLE Anime (id TEXT PRIMARY KEY, title TEXT); INSERT INTO Anime VALUES ('old:1','Foreign data');");
  foreign.close();
  const before = fs.readFileSync(file);
  assert.throws(() => initializeGalleryStore(dataDir), /UNSUPPORTED_GALLERY_SCHEMA/);
  assert.throws(() => readGallerySnapshot(dataDir), /UNSUPPORTED_GALLERY_SCHEMA/);
  assert.deepEqual(fs.readFileSync(file), before);
});
