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
