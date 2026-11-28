'use strict';

// Gallery experimental Mac-only host. No HTTP endpoint and no production preload.
// A renderer is trusted only while the exact private window + main frame + file
// location match. In particular, never serve the existing webSecurity:false UI.
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { readSnapshot, boundedLimit } = require('./snapshot.cjs');

const IPC_CHANNEL = 'gallery:read-snapshot:v1';
const PRIVATE_PARTITION = 'gallery-readonly-preview-session';

function openGalleryDataPreview({ BrowserWindow, ipcMain, session, getDatabase, previewDir }) {
  if (typeof BrowserWindow !== 'function' ||
      !ipcMain || typeof ipcMain.handle !== 'function' ||
      typeof ipcMain.removeHandler !== 'function' ||
      !session || typeof session.fromPartition !== 'function' ||
      typeof getDatabase !== 'function' ||
      typeof previewDir !== 'string' || !path.isAbsolute(previewDir)) {
    throw new TypeError('Gallery preview requires an explicit trusted Electron host');
  }
  if (ipcMain.listenerCount && ipcMain.listenerCount(IPC_CHANNEL)) {
    throw new Error('Gallery preview IPC channel already in use');
  }

  const previewFile = path.resolve(previewDir, 'preview.html');
  const expectedFrameUrl = pathToFileURL(previewFile).href;
  const privateSession = session.fromPartition(PRIVATE_PARTITION);
  // Only this in-memory session is affected; the normal StrawVerse session
  // and its existing site permissions remain untouched.
  if (privateSession && typeof privateSession.setPermissionRequestHandler === 'function') {
    privateSession.setPermissionRequestHandler((_contents, _permission, callback) => callback(false));
  }
  if (privateSession && typeof privateSession.setPermissionCheckHandler === 'function') {
    privateSession.setPermissionCheckHandler(() => false);
  }

  const win = new BrowserWindow({
    title: 'Gallery — Read-only data preview (development)',
    width: 900,
    height: 680,
    show: false,
    webPreferences: {
      preload: path.join(previewDir, 'preview-preload.cjs'),
      partition: PRIVATE_PARTITION,
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: true,
      webviewTag: false,
      nodeIntegrationInSubFrames: false,
    },
  });
  const contents = win.webContents;
  let alive = true;
  contents.setWindowOpenHandler(() => ({ action: 'deny' }));
  contents.on('will-navigate', event => event.preventDefault());
  contents.on('will-attach-webview', event => event.preventDefault());
  const deny = (code) => ({ ok: false, code });

  const handler = async (event, request) => {
    if (!alive || event?.sender !== contents ||
        !event.senderFrame || event.senderFrame !== contents.mainFrame ||
        event.senderFrame.url !== expectedFrameUrl) {
      return deny('ACCESS_DENIED');
    }
    if (!request || typeof request !== 'object' ||
        Array.isArray(request) ||
        Object.keys(request).some(k => k !== 'limit')) {
      return deny('INVALID_REQUEST');
    }
    let limit;
    try {
      limit = boundedLimit(request.limit);
    } catch {
      return deny('INVALID_REQUEST');
    }
    try {
      const db = getDatabase();
      if (!db || typeof db.prepare !== 'function') return deny('DB_UNAVAILABLE');
      return { ok: true, snapshot: readSnapshot(db, { limit }) };
    } catch {
      // Do not leak local pathnames, SQL details, or private database contents.
      return deny('READ_FAILED');
    }
  };

  ipcMain.handle(IPC_CHANNEL, handler);
  win.on('closed', () => {
    alive = false;
    ipcMain.removeHandler(IPC_CHANNEL);
  });
  win.once('ready-to-show', () => { if (alive) win.show(); });
  // Failure is reported to the host without escaping as an unhandled rejection.
  Promise.resolve().then(() => win.loadFile(previewFile)).catch(() => {
    if (alive && !win.isDestroyed()) win.close();
  });
  return win;
}

module.exports = { IPC_CHANNEL, PRIVATE_PARTITION, openGalleryDataPreview };
