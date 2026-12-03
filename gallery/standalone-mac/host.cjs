'use strict';

const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { readGallerySnapshot } = require('../integration/gallery-store.cjs');
const { boundedLimit } = require('../integration/snapshot.cjs');

const IPC_CHANNEL = 'gallery:standalone:snapshot:v1';
const PRIVATE_PARTITION = 'gallery-standalone-a2-temporary';
// Center native 14px traffic lights in the 70px A2 Mac header.
const TRAFFIC_LIGHT_POSITION = Object.freeze({ x:14, y:28 });
// Opaque native desktop backing for all six A2 themes (CSS --desktop).
// Do not expose Electron's default white surface while a native resize repaints.
const NATIVE_DESKTOP_BACKGROUND = '#0a1014';

function createGalleryHost({ electron, uiFile, dataDir, onReload, nativeSmokeWindow = false }) {
  if (!electron || typeof electron.BrowserWindow !== 'function' ||
    !electron.ipcMain || typeof electron.ipcMain.handle !== 'function' ||
    !electron.session || typeof electron.session.fromPartition !== 'function' ||
    !path.isAbsolute(uiFile) || !path.isAbsolute(dataDir) ||
    typeof onReload !== 'function' || typeof nativeSmokeWindow !== 'boolean') {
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

  // A test-only initial floating frame is essential on small hosted Mac displays:
  // macOS records native zoom's restore frame when the window is created.
  // Changing bounds AFTER creating an oversized native window is not equivalent.
  const initialFrame = nativeSmokeWindow
    ? { x: 60, y: 70, width: 820, height: 550 }
    : { width: 1260, height: 830 };
  const win = new BrowserWindow({
    title: 'Gallery — Standalone development A2',
    // Native macOS window (not frame:false or a transparent custom window).
    // Gallery fills its content area; macOS owns the outer clipping/corners.
    titleBarStyle: 'hiddenInset',
    trafficLightPosition: { ...TRAFFIC_LIGHT_POSITION },
    backgroundColor: NATIVE_DESKTOP_BACKGROUND,
    ...initialFrame, minWidth: 760, minHeight: 540,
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
  // Experimental A2-only native compositing correction: shrinking can leave
  // stale macOS shadow/surface pixels outside an already reflowed renderer.
  // Coalesce shadow recomputation while dragging; refresh once more when the
  // manual drag ends. No DOM/CSS, window geometry or shadow style changes.
  let lastWindowSize = win.getSize();
  let lastShadowInvalidation = 0;
  let shrankDuringDrag = false;
  win.on('resize', () => {
    const next = win.getSize();
    const shrinking = next[0] < lastWindowSize[0] || next[1] < lastWindowSize[1];
    lastWindowSize = next;
    if (!alive || win.isFullScreen?.() || win.isMaximized?.()) {
      shrankDuringDrag = false;
      return;
    }
    if (!shrinking) return;
    shrankDuringDrag = true;
    const now = Date.now();
    if (now - lastShadowInvalidation >= 32 && typeof win.invalidateShadow === 'function') {
      win.invalidateShadow();
      lastShadowInvalidation = now;
    }
  });
  win.on('resized', () => {
    if (!alive || !shrankDuringDrag) return;
    shrankDuringDrag = false;
    if (typeof win.invalidateShadow === 'function') win.invalidateShadow();
  });
  // Read-only state notification from native host to its own trusted view:
  // no new renderer IPC or permission is introduced. Corners are always
  // filled by Gallery; native macOS window clipping owns their outer shape.
  const nativeMode = () => win.isFullScreen?.() ? 'fullscreen'
    : win.isMaximized?.() ? 'fill' : 'normal';
  const syncNativeMode = () => {
    if (!alive || typeof contents.executeJavaScript !== 'function') return;
    const mode = nativeMode();
    // Restore native button alignment if macOS resets it after Fill/fullscreen.
    if(mode!=='fullscreen' && typeof win.setWindowButtonPosition==='function'){
      win.setWindowButtonPosition(TRAFFIC_LIGHT_POSITION);
    }
    contents.executeJavaScript(
      'document.body?.setAttribute("data-gallery-native-window-mode",'
      + JSON.stringify(mode) + ')'
    ).catch(() => {});
  };
  contents.on('did-finish-load', syncNativeMode);
  for (const event of ['maximize', 'unmaximize', 'enter-full-screen',
                       'leave-full-screen', 'restore']) {
    win.on(event, syncNativeMode);
  }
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
