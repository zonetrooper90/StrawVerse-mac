'use strict';

const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {app, BrowserWindow, ipcMain, dialog, session} = require('electron');
const {inspectDatabaseCopy} = require('./reader.cjs');
const {readSnapshot} = require('./snapshot.cjs');

app.commandLine.appendSwitch('disable-background-networking');
app.commandLine.appendSwitch('disable-component-update');
app.setAppUserModelId?.('dev.gallery.library-diagnostic');

const IPC = 'gallery-diagnostic:choose-copy:v1';
const UI = path.join(__dirname,'index.html');
const UI_URL = pathToFileURL(UI).href;
let window;
let busy = false;

function createWindow() {
  const isolated = session.fromPartition('gallery-diagnostic-offline');
  isolated.setPermissionRequestHandler((_wc, _permission, callback)=>callback(false));
  isolated.setPermissionCheckHandler(()=>false);
  isolated.webRequest.onBeforeRequest((details, callback)=>{
    // Never use HTTP(S), network URLs or non-UI local file requests.
    const allowed = [UI_URL,
      pathToFileURL(path.join(__dirname,'renderer.js')).href];
    callback({cancel:!allowed.includes(details.url)});
  });
  const win = new BrowserWindow({
    title:'Gallery Library Diagnostic — Offline',
    width:750,height:640,minWidth:580,minHeight:520,
    show:false,autoHideMenuBar:true,
    webPreferences:{
      preload:path.join(__dirname,'preload.cjs'),
      partition:'gallery-diagnostic-offline',
      sandbox:true,contextIsolation:true,nodeIntegration:false,
      webSecurity:true,webviewTag:false,devTools:false,
      nodeIntegrationInSubFrames:false,
    },
  });
  window=win;
  const wc=win.webContents;
  let live=true;
  wc.setWindowOpenHandler(()=>({action:'deny'}));
  wc.on('will-navigate',event=>event.preventDefault());
  wc.on('will-attach-webview',event=>event.preventDefault());
  ipcMain.handle(IPC, async event=>{
    if (!live || event.sender!==wc ||
        event.senderFrame!==wc.mainFrame || event.senderFrame.url!==UI_URL ||
        busy) return {ok:false,code:'ACCESS_DENIED'};
    busy=true;
    try {
      const result=await dialog.showOpenDialog(win,{
        title:'Select a disposable SQLite database copy',
        buttonLabel:'Inspect copy only',
        message:'Choose a disposable exported copy, not the live StrawVerse database.',
        properties:['openFile'],filters:[{name:'SQLite database',extensions:['db','sqlite','sqlite3']}],
      });
      if(result.canceled || result.filePaths.length!==1) return {ok:false,code:'CANCELLED'};
      return await inspectDatabaseCopy(result.filePaths[0],{readSnapshot});
    } catch {return {ok:false,code:'DIAGNOSTIC_FAILED'};}
    finally {busy=false;}
  });
  win.once('ready-to-show',()=>win.show());
  win.on('closed',()=>{
    live=false;
    ipcMain.removeHandler(IPC);
    window=null;
  });
  win.loadFile(UI).catch(()=>win.close());
}
app.whenReady().then(()=>{
  // No Express, no StrawVerse imports, no application database initialization.
  createWindow();
  app.on('activate',()=>{if(!window)createWindow();});
});
app.on('window-all-closed',()=>app.quit());
