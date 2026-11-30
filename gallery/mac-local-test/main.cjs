'use strict';

/**
 * Temporary Gallery A2 LOCAL TEST only.
 *
 * Not the development source-reload host, not StrawVerse, not a release.
 * This standalone .app contains a static, source-generated Gallery interface
 * and only reads an isolated Gallery-owned SQLite schema. Never locates,
 * imports, migrates, contacts or modifies a StrawVerse installation.
 */
const fs = require('node:fs');
const path = require('node:path');
const { app, Menu, dialog } = require('electron');
const { initializeGalleryStore } = require('../integration/gallery-store.cjs');
const { createGalleryHost } = require('./host.cjs');

const APP_NAME = 'Gallery A2 Local Test';
const DATA_FOLDER = 'Gallery-A2-Local-Test';
const UI_FILE = path.join(__dirname, 'Gallery-A2-Test.html');

app.setName(APP_NAME);
app.enableSandbox();
let host;

function showStartupError(error) {
  console.error('Gallery A2 local-test startup failed:', error);
  dialog.showErrorBox('Gallery A2 Local Test could not open',
    'The temporary Gallery test could not initialize safely. ' +
    'StrawVerse and the released Gallery were not accessed. ' +
    'No library import was attempted.');
}

app.whenReady().then(() => {
  if (process.platform !== 'darwin' || process.arch !== 'arm64') {
    throw new Error('GALLERY_A2_TEST_REQUIRES_APPLE_SILICON_MAC');
  }
  if (!app.isPackaged) {
    throw new Error('GALLERY_A2_TEST_REQUIRES_ISOLATED_PACKAGE');
  }
  if (!fs.statSync(UI_FILE).isFile()) {
    throw new Error('GALLERY_A2_TEST_INTERFACE_MISSING');
  }
  // appData is macOS Application Support. Choose an explicitly different
  // directory than StrawVerse, Gallery development and the Mac diagnostic.
  const dataDir = path.join(app.getPath('appData'), DATA_FOLDER);
  app.setPath('userData', dataDir);
  initializeGalleryStore(dataDir);
  host = createGalleryHost({
    electron: require('electron'),
    dataDir, uiFile: UI_FILE,
    // A packaged app reloads its embedded interface in place. Editable source
    // reload belongs to the separate DEVELOPMENT shell, not this package.
    onReload: async () => {},
  });
  const reload = () => {
    host.reload().catch(() => {
      dialog.showErrorBox('Gallery A2 Local Test',
        'The embedded interface could not be reloaded. No data was changed.');
    });
  };
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    { label: APP_NAME, submenu: [
      { role: 'about' },
      { type: 'separator' },
      { role: 'quit' },
    ] },
    { label: 'Edit', submenu: [
      { role: 'copy' }, { role: 'selectAll' },
    ] },
    { label: 'View', submenu: [
      { label: 'Reload Embedded Interface', accelerator: 'CmdOrCtrl+R', click: reload },
    ] },
  ]));
}).catch(error => {
  showStartupError(error);
  app.quit();
});

app.on('window-all-closed', () => app.quit());
