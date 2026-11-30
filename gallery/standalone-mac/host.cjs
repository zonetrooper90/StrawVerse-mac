'use strict';

const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { readGallerySnapshot } = require('../integration/gallery-store.cjs');
const { boundedLimit } = require('../integration/snapshot.cjs');

const IPC_CHANNEL = 'gallery:standalone:snapshot:v1';
const PRIVATE_PARTITION = 'gallery-standalone-a2-temporary';

function createGalleryHost({ electron, uiFile, dataDir, onReload }) {
  if (!electron || typeof electron.BrowserWindow !== 'function' ||
    !electron.ipcMain || typeof electron.ipcMain.handle !== 'function' ||
    !electron.session || typeof electron.session.fromPartition !== 'function' ||
    !path.isAbsolute(uiFile) || !path.isAbsolute(dataDir) ||
    typeof onReload !== 'function') {
    throw new TypeError('Gallery A2 requires an explicit, trusted host');
  }
  const { BrowserWindow, ipcMain, session } = electron;
  if (ipcMain.listenerCount && ipcMain.listenerCount(IPC_CHANNEL)) {
    throw new Error('Standalone Gallery IPC already registered');
  }
  const trustedUrl = pathToFileURL(path.resolve(uiFile)).href;
  const privateSession = session.fromPartition(PRIVATE_PARTITION);
  privateSession.setPermissionRequestHandler((_contents, _permission, callback) => callback(false));
  privateSession.setPermissionCheckHandler(() => false);
  // No network, external images, remote extension sites or imported scripts.
  // The self-contained HTML and its inline CSS/JS are the only loadable page.
  privateSession.webRequest.onBeforeRequest({ urls: ['<all_urls>'] }, (details, callback) => {
    callback({ cancel: details.url !== trustedUrl });
  });

  const win = new BrowserWindow({
    title: 'Gallery — Standalone development A2',
    width: 1260, height: 830, minWidth: 760, minHeight: 540,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      partition: PRIVATE_PARTITION,
      nodeIntegration: false,
      nodeIntegrationInSubFrames: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: true,
      webviewTag: false,
      allowRunningInsecureContent: false,
    },
  });
  const contents = win.webContents;
  let alive = true;
  let reloading = false;
  contents.setWindowOpenHandler(() => ({ action: 'deny' }));
  contents.on('will-navigate', event => event.preventDefault());
  contents.on('will-attach-webview', event => event.preventDefault());

  const handler = async (event, request) => {
    if (!alive || event?.sender !== contents ||
      !event.senderFrame || event.senderFrame !== contents.mainFrame ||
      event.senderFrame.url !== trustedUrl) return { ok:false, code:'ACCESS_DENIED' };
    if (!request || typeof request !== 'object' || Array.isArray(request) ||
      Object.keys(request).some(k => k !== 'limit')) return {ok:false,code:'INVALID_REQUEST'};
    let limit;
    try { limit = boundedLimit(request.limit); }
    catch { return {ok:false,code:'INVALID_REQUEST'}; }
    try {
      return {ok:true,snapshot:readGallerySnapshot(dataDir,{limit})};
    } catch {
      return {ok:false,code:'DATA_UNAVAILABLE'};
    }
  };
  ipcMain.handle(IPC_CHANNEL, handler);
  win.on('closed', () => {
    alive = false;
    ipcMain.removeHandler(IPC_CHANNEL);
  });
  win.once('ready-to-show', () => { if (alive) win.show(); });

  async function reload() {
    if (!alive || reloading) return false;
    reloading = true;
    try {
      // Only local source is rebuilt; Electron, SQLite and signing remain intact.
      await onReload();
      if (!alive) return false;
      await contents.loadFile(uiFile);
      return true;
    } finally { reloading = false; }
  }
  // Start loading immediately, but do not claim a working window on error.
  Promise.resolve().then(() => contents.loadFile(uiFile)).catch(() => {
    if (alive && !win.isDestroyed()) win.close();
  });
  return { win, reload, trustedUrl, handler };
}

module.exports = { createGalleryHost, IPC_CHANNEL, PRIVATE_PARTITION };
