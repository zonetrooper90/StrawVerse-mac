'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const { EventEmitter }=require('node:events');
const { DatabaseSync }=require('node:sqlite');
const { initializeGalleryStore }=require('../integration/gallery-store.cjs');
const { createGalleryHost, IPC_CHANNEL }=require('./host.cjs');

function setup(t,{nativeSmokeWindow=false}={}){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'gallery-a2-host-test-'));
 t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
 const file=initializeGalleryStore(dir);
 const db=new DatabaseSync(file);
 try{
  db.exec("INSERT INTO gallery_media (id,title,updated_at) VALUES ('gallery:ci:1','Independent CI fixture','2026-11-30')");
  db.exec("INSERT INTO gallery_history (id,media_id,episode_number,current_seconds,duration_seconds,hidden) VALUES (10,'gallery:ci:1',2,45,95,0), (11,'gallery:ci:1',3,20,95,1)");
 }finally{db.close();}
 const handlers=new Map();
 let requestHook;
 const options={};
 class FakeBrowserWindow extends EventEmitter {
  constructor(arg){
   super();
   options.window=arg;
   this.nativeSize=[arg.width,arg.height];
   this.getSize=()=>[...this.nativeSize];
   this.setSize=(w,h)=>{this.nativeSize=[w,h];this.emit('resize')};
   this.invalidateShadow=()=>{options.shadowInvalidations=(options.shadowInvalidations||0)+1};
   this.webContents=new EventEmitter();
   this.webContents.mainFrame={url:''};
   this.webContents.setWindowOpenHandler=fn=>{options.popups=fn};
   this.webContents.loadFile=async file=>{options.loaded=file;options.loadCount=(options.loadCount||0)+1};
   this.webContents.executeJavaScript=async code=>{(options.modeMessages??=[]).push(code)};
   this.setWindowButtonPosition=point=>{options.trafficPosition={...point}};
   this.getWindowButtonPosition=()=>options.trafficPosition||arg.trafficLightPosition;
   this.isDestroyed=()=>false;
   this.isFullScreen=()=>Boolean(options.fullScreen);
   this.isMaximized=()=>Boolean(options.filled);
   this.close=()=>this.emit('closed');
  }
  show(){options.shown=true}
 }
 const electron={
  BrowserWindow:FakeBrowserWindow,
  ipcMain:{
   handle:(name,fn)=>handlers.set(name,fn),
   removeHandler:name=>handlers.delete(name),
   listenerCount:name=>Number(handlers.has(name)),
  },
  session:{
   fromPartition:partition=>{
    options.partition=partition;
    return {
     setPermissionRequestHandler:fn=>{options.permission=fn},
     setPermissionCheckHandler:fn=>{options.permissionCheck=fn},
     webRequest:{onBeforeRequest:(filter,fn)=>{options.filter=filter;requestHook=fn}},
    };
   },
  },
 };
 const uiFile=path.join(dir,'gallery-a2.html');
 fs.writeFileSync(uiFile,'disposable fixture');
 let reloadCount=0;
 const host=createGalleryHost({electron,uiFile,dataDir:dir,onReload:async()=>reloadCount++,nativeSmokeWindow});
 options.reloadCount=()=>reloadCount;
 options.requestHook=()=>requestHook;
 return {handlers,host,options,dir,uiFile};
}
test('A2 opens sandboxed window with exact-frame read-only snapshot',async t=>{
 const {handlers,host,options}=setup(t);
 assert.equal(options.window.width,1260);
 assert.equal(options.window.height,830);
 assert.equal(options.window.webPreferences.sandbox,true);
 assert.equal(options.window.webPreferences.nodeIntegration,false);
 assert.equal(options.window.webPreferences.contextIsolation,true);
 assert.equal(options.window.webPreferences.webSecurity,true);
 assert.equal(options.window.webPreferences.webviewTag,false);
 assert.ok(!options.partition.startsWith('persist:'));
 assert.deepEqual(options.popups(),{action:'deny'});
 assert.equal(options.permissionCheck(),false);
 let decision;
 options.requestHook()({url:'https://remote.invalid/tracker'},r=>decision=r);
 assert.equal(decision.cancel,true);
 options.requestHook()({url:host.trustedUrl},r=>decision=r);
 assert.equal(decision.cancel,false);
 const okEvent={sender:host.win.webContents,senderFrame:host.win.webContents.mainFrame};
 okEvent.senderFrame.url=host.trustedUrl;
 const result=await handlers.get(IPC_CHANNEL)(okEvent,{limit:40});
 assert.equal(result.ok,true);
 assert.equal(result.snapshot.contract,'gallery.snapshot.v1');
 assert.deepEqual(result.snapshot.library.map(item=>item.title),['Independent CI fixture']);
 assert.deepEqual(result.snapshot.watchHistory.map(item=>item.id),[10]);
 assert(!JSON.stringify(result).includes('"id":11'));
 assert.equal((await handlers.get(IPC_CHANNEL)(okEvent,{limit:101})).code,'INVALID_REQUEST');
 assert.equal((await handlers.get(IPC_CHANNEL)(okEvent,{limit:40,sql:'DELETE'})).code,'INVALID_REQUEST');
 assert.equal((await handlers.get(IPC_CHANNEL)({...okEvent,senderFrame:{url:'file:///other'}},{limit:40})).code,'ACCESS_DENIED');
 assert.equal((await handlers.get(IPC_CHANNEL)({...okEvent,sender:{}},{limit:40})).code,'ACCESS_DENIED');
 assert.equal((await handlers.get(IPC_CHANNEL)(null,{limit:40})).code,'ACCESS_DENIED');
 host.win.emit('closed');
 assert.equal(handlers.has(IPC_CHANNEL),false);
 assert.equal((await host.handler(okEvent,{limit:40})).code,'ACCESS_DENIED');
});
test('native macOS window mode follows fullscreen/Fill state without new IPC',async t=>{
 const {host,options,handlers}=setup(t);
 assert.equal(options.window.titleBarStyle,'hiddenInset');
 assert.deepEqual(options.window.trafficLightPosition,{x:14,y:28});
 assert.notEqual(options.window.frame,false);
 assert.notEqual(options.window.transparent,true);
 host.win.webContents.emit('did-finish-load');
 assert.match(options.modeMessages.at(-1),/"normal"/);
 assert.deepEqual(host.win.getWindowButtonPosition(),{x:14,y:28});
 options.filled=true;
 host.win.emit('maximize');
 assert.match(options.modeMessages.at(-1),/"fill"/);
 options.fullScreen=true;
 host.win.emit('enter-full-screen');
 assert.match(options.modeMessages.at(-1),/"fullscreen"/);
 options.fullScreen=false;options.filled=false;
 host.win.emit('leave-full-screen');
 assert.match(options.modeMessages.at(-1),/"normal"/);
 assert.deepEqual(host.win.getWindowButtonPosition(),{x:14,y:28});
 assert.deepEqual([...handlers.keys()],[IPC_CHANNEL]);
 host.win.emit('closed');
 assert.equal(handlers.has(IPC_CHANNEL),false);
});
test('opaque native backing and shadow refresh only during shrinking',async t=>{
 const {host,options}=setup(t);
 assert.equal(options.window.backgroundColor,'#0a1014');
 assert.notEqual(options.window.transparent,true);
 assert.notEqual(options.window.hasShadow,false);
 assert.deepEqual(host.win.getSize(),[1260,830]);
 host.win.setSize(1220,800);
 assert.equal(options.shadowInvalidations,1,'first actual shrink invalidates shadow');
 host.win.setSize(1260,830);
 assert.equal(options.shadowInvalidations,1,'growing must not invalidate shadow');
 host.win.emit('resized');
 assert.equal(options.shadowInvalidations,2,'manual resize completion clears last stale pixels');
 host.win.emit('resized');
 assert.equal(options.shadowInvalidations,2,'no repeated invalidation after completion');
 options.fullScreen=true;
 host.win.setSize(1160,780);
 assert.equal(options.shadowInvalidations,2,'no shadow change during fullscreen');
 options.fullScreen=false;options.filled=true;
 host.win.setSize(1130,760);
 assert.equal(options.shadowInvalidations,2,'no shadow change during Fill');
 options.filled=false;
 host.win.emit('closed');
 host.win.setSize(1100,740);
 assert.equal(options.shadowInvalidations,2,'no changes after close');
});
test('packaged-only smoke uses a native floating initial frame before first macOS zoom',async t=>{
 const {host,options,handlers}=setup(t,{nativeSmokeWindow:true});
 assert.equal(options.window.titleBarStyle,'hiddenInset');
 assert.equal(options.window.x,60);
 assert.equal(options.window.y,70);
 assert.equal(options.window.width,820);
 assert.equal(options.window.height,550);
 assert.equal(options.window.minWidth,760);
 assert.equal(options.window.minHeight,540);
 assert.equal(options.window.webPreferences.sandbox,true);
 assert.deepEqual([...handlers.keys()],[IPC_CHANNEL]);
 host.win.emit('closed');
});
test('A2 reload replaces only derived interface and keeps database state',async t=>{
 const {host,options,dir}=setup(t);
 await new Promise(resolve=>setImmediate(resolve));
 const before=fs.readFileSync(path.join(dir,'gallery.sqlite'));
 assert.equal(await host.reload(),true);
 assert.equal(options.reloadCount(),1);
 assert.equal(options.loaded,path.join(dir,'gallery-a2.html'));
 assert.deepEqual(fs.readFileSync(path.join(dir,'gallery.sqlite')),before);
 host.win.emit('closed');
 assert.equal(await host.reload(),false);
});
