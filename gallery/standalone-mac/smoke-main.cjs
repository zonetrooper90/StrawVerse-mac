'use strict';
// A2 macOS ARM64 REAL Electron smoke with disposable Gallery-owned SQLite only.
// Verifies empty state, one seeded visible history record, hidden exclusion,
// no demo contamination and reloading UI without native app/package rebuild.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const { execFileSync }=require('node:child_process');
const { DatabaseSync }=require('node:sqlite');
const electron=require('electron');
const {app}=electron;
const {initializeGalleryStore}=require('../integration/gallery-store.cjs');
const {createGalleryHost}=require('./host.cjs');

const started=Date.now();
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'gallery-a2-mac-smoke-'));
const uiFile=path.join(dir,'Gallery-A2-disposable.html');
app.setPath('userData',dir);
const resultFile=process.env.GALLERY_A2_SMOKE_RESULT||path.join(dir,'smoke-result.json');
let host;
let done=false;
const watchdog=setTimeout(()=>finish(false,'TIMEOUT_WAITING_FOR_STANDALONE_GALLERY'),120000);
function finish(ok,message,evidence={}){
 if(done)return;
 done=true;clearTimeout(watchdog);
 const result={ok,message,evidence,platform:process.platform,arch:process.arch,
   electron:process.versions.electron,elapsedMs:Date.now()-started,
   disposableGalleryDatabaseOnly:true};
 try{fs.mkdirSync(path.dirname(resultFile),{recursive:true});fs.writeFileSync(resultFile,JSON.stringify(result,null,2)+'\n');}catch{}
 console.log('GALLERY_A2_MAC_SMOKE '+JSON.stringify(result));
 try{host?.win.close();}catch{}
 app.exit(ok?0:1);
}
process.on('uncaughtException',e=>finish(false,'UNCAUGHT '+e.message));
process.on('unhandledRejection',e=>finish(false,'REJECTION '+String(e)));
function buildUi(){
 execFileSync('python3',[path.join(__dirname,'build-ui.py'),'--output',uiFile,'--mode','development','--appearance-preview'],{
  cwd:path.join(__dirname,'..','..'),timeout:60000,encoding:'utf8',
 });
}
async function inspect(){
 return host.win.webContents.executeJavaScript(
  '({phase:document.body.dataset.galleryA2,'+
  'counts:window.galleryA2State,'+
  'library:demo.map(x=>x.name),history:whRecords.map(x=>x.title),'+
  'view:state.view,activeTab:document.querySelector(".tab.active")?.dataset.view,'+
  'visibleHeading:tabPages.discover.querySelector("h1")?.textContent,'+
  'visibleOffset:Math.abs(tabPages.discover.getBoundingClientRect().left-tabPagesViewport.getBoundingClientRect().left),' +
  'libraryInert:tabPages.library.inert,discoverInert:tabPages.discover.inert,'+
  'nativeWindow:document.body.classList.contains("gallery-a2-integrated-window"),'+
  'bodyPadding:getComputedStyle(document.body).paddingTop,'+
  'outerRadius:getComputedStyle(document.querySelector(".app")).borderTopLeftRadius,'+
  'appFrame:(()=>{const r=document.querySelector(".app").getBoundingClientRect();return [r.x,r.y,r.width,r.height]})(),'+
  'viewport:[innerWidth,innerHeight],'+
  'hiddenSample:document.body.textContent.includes("HIDDEN CI RECORD"),'+
  'fictional:demo.some(x=>x.id.startsWith("demo:")),'+
  'bridgeKeys:Object.keys(window.galleryStandalone||{}),'+
  'sandboxed:window.process===undefined})');
}
async function waitReady(){
 const until=Date.now()+25000;
 while(Date.now()<until){
  const v=await inspect();
  if(v.phase==='ready'||v.phase==='unavailable')return v;
  await new Promise(resolve=>setTimeout(resolve,200));
 }
 throw Error('A2_RENDERER_TIMEOUT');
}
async function run(){
 assert.equal(process.platform,'darwin');
 assert.equal(process.arch,'arm64');
 const version=execFileSync('/usr/bin/sw_vers',['-productVersion'],{encoding:'utf8'}).trim();
 assert.match(version,/^27\./,'actual macOS 27.x required');
 initializeGalleryStore(dir);
 buildUi();
 host=createGalleryHost({electron,uiFile,dataDir:dir,onReload:async()=>buildUi()});
 const initial=await waitReady();
 assert.equal(initial.phase,'ready');
 assert.deepEqual(initial.library,[]);
 assert.deepEqual(initial.history,[]);
 assert.equal(initial.view,'discover');
 assert.equal(initial.activeTab,'discover');
 assert.equal(initial.visibleHeading,'Discover');
 assert(initial.visibleOffset<2,'Discover panel must actually occupy the viewport on first load');
 assert.equal(initial.libraryInert,true);
 assert.equal(initial.discoverInert,false);
 assert.equal(initial.nativeWindow,true);
 assert.equal(host.win.getBackgroundColor().toLowerCase(),'#0a1014',
  'real Electron window must keep an opaque dark native backing while shrinking');
 assert.equal(host.win.hasShadow(),true,'macOS native window shadow preserved');
 assert.equal(initial.bodyPadding,'0px');
 assert.equal(initial.outerRadius,'0px');
 assert(Math.abs(initial.appFrame[0])<1&&Math.abs(initial.appFrame[1])<1);
 assert(Math.abs(initial.appFrame[2]-initial.viewport[0])<2);
 assert(Math.abs(initial.appFrame[3]-initial.viewport[1])<2);
 assert.equal(initial.sandboxed,true);
 assert.deepEqual(initial.bridgeKeys,['readSnapshot']);
 assert.equal(initial.fictional,false);
 // Exact pinned Rev 06 appearance is deliberately exercised in REAL Electron,
 // not just a generated HTML file. The packaged A2 release path is unchanged.
 const appearanceProbe=()=>host.win.webContents.executeJavaScript(`(() => ({
  preview:document.body.dataset.galleryPreview,
  mode:document.body.dataset.galleryMode,
  tint:document.body.dataset.galleryTint,
  headerHeight:document.querySelector('.top').getBoundingClientRect().height,
  settingsAvailable:typeof showSettings==='function',
  bg:getComputedStyle(document.body).getPropertyValue('--bg').trim(),
 }))()`);
 const appearanceInitial=await appearanceProbe();
 assert.equal(appearanceInitial.preview,'on','real native renderer has pinned Rev 06');
 assert.equal(appearanceInitial.mode,'dark','native initial appearance defaults to Dark');
 assert.equal(appearanceInitial.tint,'mint','native initial tint defaults to Mint');
 assert(appearanceInitial.settingsAvailable,'native appearance Settings function retained');
 assert(Math.abs(appearanceInitial.headerHeight-70)<1,'native header geometry retained by appearance');
 await host.win.webContents.executeJavaScript(`(() => {
  document.getElementById('settings').click();
  const light=document.querySelector('[data-gallery-mode="light"]');
  const rose=document.querySelector('[data-gallery-tint="rose"]');
  if(!light||!rose)throw Error('Native appearance choices absent');
  light.click();rose.click();
 })()`);
 const appearanceLight=await appearanceProbe();
 assert.equal(appearanceLight.mode,'light','real native Light mode selection');
 assert.equal(appearanceLight.tint,'rose','real native Rose tint selection');
 assert.notEqual(appearanceLight.bg,appearanceInitial.bg,'native Light tint must change canvas token');
 assert(Math.abs(appearanceLight.headerHeight-70)<1,'Light mode preserves native header geometry');
 await host.win.webContents.executeJavaScript(`(() => {
  document.querySelector('[data-gallery-mode="dark"]').click();
  document.querySelector('[data-gallery-tint="mint"]').click();
  document.getElementById('settings').click();
 })()`);
 const appearanceRestored=await appearanceProbe();
 assert.equal(appearanceRestored.mode,'dark','Dark restored before existing smoke');
 assert.equal(appearanceRestored.tint,'mint','Mint restored before existing smoke');

 // Hosted Mac screens may constrain the requested 1260px window below
 // the approved 1100px responsive cutoff. Assert against the ACTUAL viewport
 // first; exercise BOTH responsive branches in the disposable renderer using
 // temporary zoom, then restore native zoom before all later smoke checks.
 const layoutProbe=()=>host.win.webContents.executeJavaScript(`(() => {
  const header=document.querySelector('.top').getBoundingClientRect();
  const nav=document.querySelector('.top .tabs').getBoundingClientRect();
  const setting=document.getElementById('settings').getBoundingClientRect();
  const labels=[...document.querySelectorAll('.top .tabs>.tab')].map(tab=>{
   const span=tab.querySelector('.tab-label-wrap>span');
   return {name:tab.dataset.view,ariaLabel:tab.getAttribute('aria-label'),
    tooltip:tab.getAttribute('title'),maxWidth:getComputedStyle(span).maxWidth,
    renderedWidth:span.getBoundingClientRect().width};
  });
  return {headerHeight:header.height,navCenter:(nav.left+nav.right)/2,
   settingsRight:setting.right,viewport:innerWidth,
   compactMedia:matchMedia('(max-width: 1100px)').matches,
   brandHidden:getComputedStyle(document.querySelector('.top .brand')).display==='none',
   labels};
 })()`);
 const checkHeaderLayout=(layout,compact,stage)=>{
  assert.equal(layout.viewport<=1100,compact,stage+' viewport breakpoint: '+JSON.stringify(layout));
  assert.equal(layout.compactMedia,compact,stage+' responsive CSS media query');
  assert.equal(layout.brandHidden,true,stage+' redundant branding hidden');
  assert(Math.abs(layout.headerHeight-70)<1,stage+' A2 native header height');
  assert(Math.abs(layout.navCenter-layout.viewport/2)<1,stage+' nav window centering');
  assert(Math.abs(layout.viewport-layout.settingsRight-14)<1,stage+' right edge symmetry');
  assert.deepEqual(layout.labels.map(label=>label.name),['discover','library','downloads'],
   stage+' three tabs must be present');
  for(const label of layout.labels){
   const expected=label.name.charAt(0).toUpperCase()+label.name.slice(1);
   assert.equal(label.ariaLabel,expected,stage+' accessible tab name');
   assert.equal(label.tooltip,expected,stage+' tab tooltip');
   assert.equal(label.maxWidth==='0px',compact,
    stage+' '+expected+' label must match breakpoint: '+JSON.stringify(label));
   if(compact)assert(label.renderedWidth<1,stage+' '+expected+' label must be visually hidden');
   else assert(label.renderedWidth>1,stage+' '+expected+' label must be visible');
  }
 };
 const nativeLayout=await layoutProbe();
 checkHeaderLayout(nativeLayout,nativeLayout.viewport<=1100,'actual native viewport');
 const originalZoom=host.win.webContents.getZoomFactor();
 try{
  for(const [factor,compact] of [[0.65,false],[1.6,true]]){
   host.win.webContents.setZoomFactor(factor);
   // Allow the existing 180ms max-width transition to finish; never disable it.
   await new Promise(resolve=>setTimeout(resolve,300));
   checkHeaderLayout(await layoutProbe(),compact,'responsive zoom '+factor);
  }
 }finally{
  host.win.webContents.setZoomFactor(originalZoom);
  await new Promise(resolve=>setTimeout(resolve,300));
 }
 const restoredLayout=await layoutProbe();
 checkHeaderLayout(restoredLayout,nativeLayout.viewport<=1100,'restored native viewport');
 assert(Math.abs(restoredLayout.viewport-nativeLayout.viewport)<2,'restore native CSS viewport');
 assert.deepEqual(host.win.getWindowButtonPosition(),{x:14,y:28},'native button alignment');

 // Search expansion must no longer change titlebar layout width on macOS.
 const searchProbe=()=>host.win.webContents.executeJavaScript(
  '({expanded:document.getElementById("search").getAttribute("aria-expanded"),'+
  'fieldWidth:document.getElementById("header-search-field").getBoundingClientRect().width,'+
  'cssWidth:getComputedStyle(document.getElementById("header-search-field")).width,'+
  'padding:getComputedStyle(document.getElementById("header-search-field")).padding,'+
  'capsule:getComputedStyle(document.getElementById("header-search")).getPropertyValue("--g1-capsule-width"),'+
  'transition:getComputedStyle(document.getElementById("header-search-field")).transitionProperty,'+
  'clipPath:getComputedStyle(document.getElementById("header-search-field")).clipPath,'+
  'reducedMotion:window.matchMedia("(prefers-reduced-motion: reduce)").matches,'+
  'bodySeeded:document.body.classList.contains("gallery-a2-integrated-window")})');
 const beforeSearch=await searchProbe();
 assert.equal(beforeSearch.expanded,'false');
 assert.equal(beforeSearch.bodySeeded,true);
 assert(beforeSearch.fieldWidth>100,'native search field must have a real closed-state width: '+JSON.stringify(beforeSearch));
 // Native macOS CI may report Reduce Motion. Respect the approved CSS:
 // clip-path animation in normal motion; transition:none with Reduce Motion.
 const searchTransitions=beforeSearch.transition.split(',').map(x=>x.trim());
 assert(!searchTransitions.includes('width'),'search must not animate its width');
 if(beforeSearch.reducedMotion){
  assert.equal(beforeSearch.transition,'none','reduced motion must disable search animation');
 }else{
  assert(searchTransitions.includes('clip-path'),'normal motion must animate clip-path');
 }
 assert.match(beforeSearch.clipPath,/^inset\(/,'search reveal must retain clip-path geometry');
 await host.win.webContents.executeJavaScript('document.getElementById("search").click()');
 const openSearch=await searchProbe();
 assert.equal(openSearch.expanded,'true');
 assert(Math.abs(openSearch.fieldWidth-beforeSearch.fieldWidth)<1,
  'search reveal must not resize its field: '+JSON.stringify({beforeSearch,openSearch}));
 assert.equal(openSearch.padding,beforeSearch.padding,'search padding must remain unchanged');
 await host.win.webContents.executeJavaScript('document.getElementById("search").click()');
 const closedSearch=await searchProbe();
 assert.equal(closedSearch.expanded,'false');
 assert(Math.abs(closedSearch.fieldWidth-beforeSearch.fieldWidth)<1,
  'search close must retain field width: '+JSON.stringify({beforeSearch,closedSearch}));
 assert.equal(closedSearch.padding,beforeSearch.padding,'search close must retain field padding');

 const db=new DatabaseSync(path.join(dir,'gallery.sqlite'));
 try{
  db.exec("INSERT INTO gallery_media (id,title,status,updated_at) VALUES ('gallery:a2:ci','A2 independent library sample','Watching','2026-11-30')");
  db.exec("INSERT INTO gallery_history (id,media_id,episode_number,current_seconds,duration_seconds,last_watched,hidden) VALUES (12,'gallery:a2:ci',2,45,95,'2026-11-30',0),(13,'gallery:a2:ci',3,22,95,'2026-11-30',1)");
 }finally{db.close();}
 const before=fs.readFileSync(path.join(dir,'gallery.sqlite'));
 const changed=await host.reload();
 assert.equal(changed,true);
 const after=await waitReady();
 assert.equal(after.phase,'ready');
 assert.equal(after.view,'discover');
 assert.equal(after.activeTab,'discover');
 assert.equal(after.visibleHeading,'Discover');
 assert(after.visibleOffset<2,'Discover panel must actually occupy the viewport after reload');
 assert.equal(after.libraryInert,true);
 assert.equal(after.discoverInert,false);
 assert.equal(after.nativeWindow,true);
 assert.equal(after.bodyPadding,'0px');
 assert.equal(after.outerRadius,'0px');
 assert(Math.abs(after.appFrame[0])<1&&Math.abs(after.appFrame[1])<1);
 assert(Math.abs(after.appFrame[2]-after.viewport[0])<2);
 assert(Math.abs(after.appFrame[3]-after.viewport[1])<2);
 assert.deepEqual(after.library,['A2 independent library sample']);
 assert.deepEqual(after.history,['A2 independent library sample']);
 assert.equal(after.hiddenSample,false);
 assert.equal(after.fictional,false);
 assert.equal(after.counts.library,1);
 assert.equal(after.counts.history,1);
 assert.deepEqual(fs.readFileSync(path.join(dir,'gallery.sqlite')),before);
 finish(true,'A2_NATIVE_GALLERY_OWNED_EMPTY_SEEDED_RELOAD_PASSED',{
  macosVersion:version,initialCounts:initial.counts,afterCounts:after.counts,
  noDemoRecords:true,unchangedGalleryDatabase:true,
 });
}
app.whenReady().then(run).catch(e=>finish(false,'SMOKE_FAILURE '+e.message));
