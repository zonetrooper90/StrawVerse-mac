'use strict';

// macOS GitHub-hosted-runner experiment: boot a REAL Electron BrowserWindow,
// populate a disposable in-memory SQLite fixture, read through the real
// sandboxed preload/IPC/renderer, then verify DOM results and unchanged rows.
// This NEVER opens StrawVerse's production database and is NOT a packaged-app
// or personal-Mac acceptance test.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { app, BrowserWindow, ipcMain, session } = require('electron');
const { DatabaseSync } = require('node:sqlite');
const { openGalleryDataPreview, IPC_CHANNEL } = require('./preview-host.cjs');

const RESULT_FILE = process.env.GALLERY_MAC_SMOKE_RESULT || path.join(os.tmpdir(), 'gallery-macos-smoke-result.json');
const tempData = fs.mkdtempSync(path.join(os.tmpdir(), 'gallery-macos-preview-'));
app.setPath('userData', tempData);

let db;
let win;
let done = false;
const started = Date.now();
const expectedMajor = process.env.GALLERY_EXPECTED_MACOS_MAJOR || '';
// Query the operating system itself: Xcode toolchain versions and runner labels
// are NOT evidence of the actual installed macOS point release.
let macosVersion;
try {
  macosVersion = execFileSync('/usr/bin/sw_vers', ['-productVersion'], {
    encoding: 'utf8',
    timeout: 5000,
  }).trim();
} catch (error) {
  console.error('Cannot identify the real macOS version:', error.message);
  process.exit(1);
}
if (!/^\d+\.\d+(?:\.\d+)?$/.test(macosVersion)) {
  console.error('Unexpected macOS version response:', macosVersion);
  process.exit(1);
}
if (expectedMajor && !macosVersion.startsWith(expectedMajor + '.')) {
  console.error('Wrong runner OS version:', macosVersion, 'expected', expectedMajor);
  process.exit(1);
}


function finish(ok, message, evidence = {}) {
  if (done) return;
  done = true;
  clearTimeout(watchdog);
  const result = {
    ok,
    message,
    evidence,
    platform: process.platform,
    macosVersion,
    expectedMacosMajor: expectedMajor || null,
    architecture: process.arch,
    electron: process.versions.electron,
    node: process.versions.node,
    elapsedMs: Date.now() - started,
    disposableDatabaseOnly: true,
  };
  try {
    fs.mkdirSync(path.dirname(RESULT_FILE), { recursive: true });
    fs.writeFileSync(RESULT_FILE, JSON.stringify(result, null, 2) + '\n', 'utf8');
  } catch (error) {
    console.error('Unable to write smoke evidence:', error.message);
  }
  console.log('GALLERY_MAC_SMOKE ' + JSON.stringify(result));
  try { if (win && !win.isDestroyed()) win.close(); } catch (_) {}
  try { if (db) db.close(); } catch (_) {}
  app.exit(ok ? 0 : 1);
}

const watchdog = setTimeout(() => finish(false, 'TIMEOUT_WAITING_FOR_REAL_ELECTRON_WINDOW'), 90000);
process.on('uncaughtException', error => finish(false, 'UNCAUGHT_EXCEPTION: ' + error.message));
process.on('unhandledRejection', error => finish(false, 'UNHANDLED_REJECTION: ' + String(error)));

function seed() {
  db = new DatabaseSync(':memory:');
  db.exec([
    'CREATE TABLE Anime (id TEXT PRIMARY KEY, title TEXT, status TEXT, provider TEXT, description TEXT, image_url TEXT, MalID TEXT, last_updated DATE);',
    'CREATE TABLE MyAnimeList (id TEXT PRIMARY KEY, totalEpisodes INTEGER, watched INTEGER);',
    'CREATE TABLE WatchHistory (id INTEGER PRIMARY KEY, anime_id TEXT, anime_title TEXT, episode_number NUMERIC, current_time REAL, duration REAL, is_completed INTEGER, last_watched TEXT, sub_dub TEXT, hidden INTEGER);',
    "INSERT INTO Anime VALUES ('ci:one','Real CI Sample','Watching','local','Test only',NULL,NULL,'2026-11-29');",
    "INSERT INTO WatchHistory VALUES (1,'ci:one','Real CI Sample',2,45,95,0,'2026-11-29','sub',0);",
    "INSERT INTO WatchHistory VALUES (2,'ci:one','HIDDEN RECORD',3,20,95,0,'2026-11-29','sub',1);",
  ].join('\n'));
  // An additional SQLite-native safeguard independent of the snapshot reader:
  // even a future accidental DML query must fail during this smoke exercise.
  db.exec('PRAGMA query_only = ON');
}

async function displayedData(contents) {
  return contents.executeJavaScript('({status:document.getElementById("status").textContent,titles:Array.from(document.querySelectorAll("#titles strong"),x=>x.textContent),history:Array.from(document.querySelectorAll("#history strong"),x=>x.textContent),titleCount:document.getElementById("title-count").textContent,historyCount:document.getElementById("history-count").textContent,historyProgress:document.querySelectorAll("#history progress").length,nonReadOnlyControls:document.querySelectorAll("input,textarea,select,video,audio,form").length})');
}

async function waitForStatus(contents) {
  const cutoff = Date.now() + 18000;
  while (Date.now() < cutoff) {
    const data = await displayedData(contents);
    if (data.status.includes('No changes were saved.') || data.status.includes('unavailable')) return data;
    await new Promise(resolve => setTimeout(resolve, 150));
  }
  throw new Error('RENDERER_STATUS_TIMEOUT');
}

async function smoke() {
  assert.equal(process.platform, 'darwin', 'macOS runner required');
  assert.equal(typeof BrowserWindow, 'function');
  seed();
  const baseline = db.prepare('SELECT COUNT(*) AS count FROM WatchHistory').get().count;
  assert.equal(baseline, 2);
  assert.throws(() => db.prepare("DELETE FROM WatchHistory").run(), 'fixture must be database-enforced read-only');

  win = openGalleryDataPreview({
    BrowserWindow,
    ipcMain,
    session,
    previewDir: __dirname,
    getDatabase: () => db,
  });
  await new Promise((resolve, reject) => {
    win.webContents.once('did-finish-load', resolve);
    win.webContents.once('did-fail-load', (_event, code, description) => reject(new Error('LOAD_FAILED ' + code + ' ' + description)));
    win.webContents.once('render-process-gone', (_event, details) => reject(new Error('RENDERER_GONE ' + details.reason)));
  });
  const first = await waitForStatus(win.webContents);
  assert.match(first.status, /1 catalogue items and 1 history entries/);
  assert.deepEqual(first.titles, ['Real CI Sample']);
  assert.deepEqual(first.history, ['Real CI Sample']);
  assert.equal(first.titleCount, '1 titles');
  assert.equal(first.historyCount, '1 entries');
  assert.equal(first.historyProgress, 1);
  assert.equal(first.nonReadOnlyControls, 0);
  assert(!JSON.stringify(first).includes('HIDDEN RECORD'));

  await win.webContents.executeJavaScript('document.getElementById("refresh").click()');
  const second = await waitForStatus(win.webContents);
  assert.deepEqual(second.titles, ['Real CI Sample']);
  assert.deepEqual(second.history, ['Real CI Sample']);
  assert.equal(db.prepare('SELECT COUNT(*) AS count FROM WatchHistory').get().count, baseline);
  assert.equal(db.prepare('SELECT COUNT(*) AS count FROM Anime').get().count, 1);

  const closed = new Promise(resolve => win.once('closed', resolve));
  win.close();
  await closed;
  // A second ipcMain.handle with the same name must be possible: the preview
  // window's close handler has revoked its private channel.
  ipcMain.handle(IPC_CHANNEL, () => undefined);
  ipcMain.removeHandler(IPC_CHANNEL);
  finish(true, 'REAL_ELECTRON_RENDERER_AND_READ_ONLY_IPC_PASSED', {
    first, second, unchangedDatabaseRows: baseline, ipcRevoked: true,
  });
}

app.whenReady().then(smoke).catch(error => finish(false, 'SMOKE_ERROR: ' + error.message));
