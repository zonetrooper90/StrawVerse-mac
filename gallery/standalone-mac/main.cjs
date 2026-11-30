'use strict';
// Separate Gallery Electron DEVELOPMENT host; not StrawVerse startup and
// not yet a signed/notarized/distributed app. Gallery-only storage and reloadable
// modular Gallery UI. No import, network, providers, MPV or writable renderer IPC.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { app, Menu, dialog } = require('electron');
const { initializeGalleryStore } = require('../integration/gallery-store.cjs');
const { createGalleryHost } = require('./host.cjs');

app.setName('Gallery Development');
app.enableSandbox();
const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'gallery-a2-ui-'));
const uiFile = path.join(tempRoot, 'Gallery-Standalone-Development.html');
const builder = path.join(__dirname, 'build-ui.py');
const dataDir = path.join(app.getPath('appData'), 'Gallery-Standalone-Development');
let host;

function rebuildInterface() {
  execFileSync('python3', [builder, '--output', uiFile, '--mode', 'full'], {
    cwd: path.join(__dirname, '..', '..'),
    encoding: 'utf8',
    timeout: 60000,
    maxBuffer: 1024 * 1024,
  });
}
function reportBuildFailure() {
  dialog.showErrorBox('Gallery development interface',
    'The interface could not be rebuilt safely. Existing Gallery data was not modified.');
}
app.whenReady().then(async () => {
  if (process.platform !== 'darwin' || app.isPackaged) {
    throw new Error('STANDALONE_A2_IS_DEVELOPMENT_ONLY');
  }
  initializeGalleryStore(dataDir);
  app.setPath('userData', dataDir);
  rebuildInterface();
  host = createGalleryHost({
    electron:require('electron'), uiFile, dataDir,
    onReload:async () => rebuildInterface(),
  });
  const reload = () => { host.reload().catch(reportBuildFailure); };
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    {label:'Gallery Development',submenu:[{role:'about'}, {type:'separator'}, {role:'quit'}]},
    {label:'Edit',submenu:[{role:'undo'}, {role:'redo'}, {type:'separator'},
      {role:'cut'},{role:'copy'},{role:'paste'},{role:'selectAll'}]},
    {label:'View',submenu:[
      {label:'Reload Gallery Interface',accelerator:'CmdOrCtrl+R',click:reload},
    ]},
  ]));
}).catch(() => {
  reportBuildFailure();
  app.quit();
});
app.on('window-all-closed', () => app.quit());
app.on('before-quit', () => {
  try { fs.rmSync(tempRoot,{recursive:true,force:true}); } catch {}
});
