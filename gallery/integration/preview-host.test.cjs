'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const { EventEmitter } = require('node:events');
const { pathToFileURL } = require('node:url');
const { openGalleryDataPreview, IPC_CHANNEL, PRIVATE_PARTITION } = require('./preview-host.cjs');

const previewDir = __dirname;
const frameUrl = pathToFileURL(path.join(previewDir, 'preview.html')).href;
const tick = () => new Promise(resolve => setImmediate(resolve));

function fixture({ getDatabase = () => ({
  prepare(sql) {
    assert.match(sql, /^\s*SELECT\b/);
    return { all: () => sql.includes('FROM Anime AS a')
      ? [{ id: 'real:1', title: 'Real Anime', status: 'Ongoing' }]
      : [{ id: 2, media_id: 'real:1', title: 'Real Anime', episode_number: 1 }] };
  },
}) } = {}) {
  const handlers = new Map();
  const ipcMain = {
    handle: (name, handler) => {
      assert.equal(handlers.has(name), false, 'duplicate handler');
      handlers.set(name, handler);
    },
    removeHandler: name => handlers.delete(name),
  };
  const privateSession = {
    permissionRequest: null,
    permissionCheck: null,
    setPermissionRequestHandler(handler) { this.permissionRequest = handler; },
    setPermissionCheckHandler(handler) { this.permissionCheck = handler; },
  };
  const session = {
    fromPartition(partition) {
      assert.equal(partition, PRIVATE_PARTITION);
      return privateSession;
    },
  };
  class FakeWindow extends EventEmitter {
    constructor(options) {
      super();
      this.options = options;
      this.webContents = new EventEmitter();
      this.webContents.mainFrame = { url: 'about:blank' };
      this.webContents.setWindowOpenHandler = fn => { this.windowOpenHandler = fn; };
      this.isDestroyed = () => false;
    }
    loadFile(file) {
      this.loaded = file;
      this.webContents.mainFrame.url = pathToFileURL(file).href;
      return Promise.resolve();
    }
    show() { this.shown = true; }
    close() { this.emit('closed'); }
  }
  const win = openGalleryDataPreview({ BrowserWindow: FakeWindow, ipcMain, session, getDatabase, previewDir });
  const invoke = (event, request) => handlers.get(IPC_CHANNEL)(event, request);
  const event = () => ({ sender: win.webContents, senderFrame: win.webContents.mainFrame });
  return { win, handlers, invoke, event, privateSession };
}

test('sets up an isolated sandboxed window with no Node or network exceptions', async () => {
  const { win, privateSession } = fixture();
  await tick();
  assert.equal(win.loaded, path.join(previewDir, 'preview.html'));
  assert.equal(win.options.webPreferences.sandbox, true);
  assert.equal(win.options.webPreferences.contextIsolation, true);
  assert.equal(win.options.webPreferences.nodeIntegration, false);
  assert.equal(win.options.webPreferences.webSecurity, true);
  assert.equal(win.options.webPreferences.partition, PRIVATE_PARTITION);
  assert.equal(win.windowOpenHandler().action, 'deny');
  let navigated = false;
  win.webContents.emit('will-navigate', { preventDefault() { navigated = true; } });
  assert.equal(navigated, true);
  assert.equal(privateSession.permissionCheck(), false);
  let granted = true;
  privateSession.permissionRequest(null, 'camera', value => { granted = value; });
  assert.equal(granted, false);
  win.emit('ready-to-show');
  assert.equal(win.shown, true);
  win.close();
});

test('accepts the exact private window and main frame, returning a versioned snapshot', async () => {
  const f = fixture();
  await tick();
  const result = await f.invoke(f.event(), { limit: 2 });
  assert.equal(result.ok, true);
  assert.equal(result.snapshot.contract, 'gallery.snapshot.v1');
  assert.equal(result.snapshot.library[0].title, 'Real Anime');
  assert.equal(result.snapshot.watchHistory[0].mediaId, 'real:1');
  assert.equal(f.win.webContents.mainFrame.url, frameUrl);
  f.win.close();
});

test('denies the existing StrawVerse window, foreign frames and navigation changes', async () => {
  let accessedDb = 0;
  const f = fixture({ getDatabase: () => { accessedDb += 1; return null; } });
  await tick();
  const real = f.event();
  assert.deepEqual(await f.invoke({ sender: {}, senderFrame: real.senderFrame }, { limit: 20 }), { ok: false, code: 'ACCESS_DENIED' });
  assert.deepEqual(await f.invoke({ sender: real.sender, senderFrame: { url: frameUrl } }, { limit: 20 }), { ok: false, code: 'ACCESS_DENIED' });
  f.win.webContents.mainFrame.url = 'https://other.invalid';
  assert.deepEqual(await f.invoke(real, { limit: 20 }), { ok: false, code: 'ACCESS_DENIED' });
  assert.equal(accessedDb, 0);
  f.win.close();
});

test('rejects malformed or oversized requests without touching database', async () => {
  let accessedDb = 0;
  const f = fixture({ getDatabase: () => { accessedDb += 1; return null; } });
  await tick();
  for (const bad of [null, [], { limit: 0 }, { limit: -1 }, { limit: 101 }, { limit: '1' }, { limit: 2.5 }, { query: 'DELETE' }, { limit: 1, extra: true }]) {
    assert.deepEqual(await f.invoke(f.event(), bad), { ok: false, code: 'INVALID_REQUEST' });
  }
  assert.equal(accessedDb, 0);
  f.win.close();
});

test('fails closed when the existing app database is not initialized', async () => {
  const f = fixture({ getDatabase: () => null });
  await tick();
  assert.deepEqual(await f.invoke(f.event(), { limit: 5 }), { ok: false, code: 'DB_UNAVAILABLE' });
  f.win.close();
});

test('redacts database errors instead of exposing local paths, SQL or stack traces', async () => {
  const f = fixture({ getDatabase: () => ({
    prepare() { throw new Error('PRIVATE path /Users/example/Library/secret.db'); },
  }) });
  await tick();
  assert.deepEqual(await f.invoke(f.event(), {}), { ok: false, code: 'READ_FAILED' });
  f.win.close();
});

test('revokes its IPC handler when the private window closes', async () => {
  const f = fixture();
  await tick();
  const saved = f.handlers.get(IPC_CHANNEL);
  f.win.close();
  assert.equal(f.handlers.has(IPC_CHANNEL), false);
  assert.deepEqual(await saved(f.event(), {}), { ok: false, code: 'ACCESS_DENIED' });
});

test('preview HTML forbids network, media and framing, with DOM-only text renderer', () => {
  const html = fs.readFileSync(path.join(previewDir, 'preview.html'), 'utf8');
  const js = fs.readFileSync(path.join(previewDir, 'preview-renderer.js'), 'utf8');
  const preload = fs.readFileSync(path.join(previewDir, 'preview-preload.cjs'), 'utf8');
  assert.match(html, /connect-src 'none'/);
  assert.match(html, /media-src 'none'/);
  assert.match(html, /frame-src 'none'/);
  assert.match(html, /script-src 'self'/);
  assert.doesNotMatch(js, /innerHTML|localStorage|fetch\(|XMLHttpRequest/);
  assert.match(js, /textContent/);
  // A read-only dual-panel screen uses only text nodes and inert progress.
  assert.match(html, /id="catalogue-heading"/);
  assert.match(html, /id="history-heading"/);
  assert.match(html, /id="title-count"/);
  assert.match(html, /id="history-count"/);
  assert.match(js, /document\.createElement/);
  assert.match(js, /gallery\.snapshot\.v1/);
  assert.doesNotMatch(html, /<(?:a|form|input|video|audio|img)\b/i);
  assert.equal((html.match(/<button\b/g) || []).length, 1);

  assert.match(preload, /contextBridge\.exposeInMainWorld\('gallerySnapshot'/);
  assert.doesNotMatch(preload, /ipcRenderer\.send\(/);
});

test('existing application invokes preview only via developer-only macOS command flag', () => {
  const gui = fs.readFileSync(path.join(__dirname, '..', '..', 'electron', 'gui.js'), 'utf8');
  assert.match(gui, /process\.platform === "darwin"/);
  assert.match(gui, /!app\.isPackaged/);
  assert.match(gui, /process\.argv\.includes\("--gallery-data-preview"\)/);
  assert.equal((gui.match(/openGalleryDataPreview\(\{/g) || []).length, 1);
});
