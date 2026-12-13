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

// CI-only macOS packaged-GUI smoke: the app itself checks its real renderer,
// read-only data bridge and embedded-HTML reload. This opt-in path does not run
// for normal users and never accesses imported or existing StrawVerse records.
async function runPackagedSmoke(dataDir) {
  const reportPath = process.env.GALLERY_A2_PACKAGED_SMOKE_RESULT;
  if (!reportPath) return;
  if (!path.isAbsolute(reportPath) || !reportPath.endsWith('.json')) {
    throw new Error('INVALID_PACKAGED_SMOKE_RESULT_PATH');
  }
  let finished = false;
  function finish(ok, message, evidence = {}) {
    if (finished) return;
    finished = true;
    clearTimeout(watchdog);
    const result = {
      ok, message, evidence,
      app: APP_NAME,
      packaged: app.isPackaged,
      arch: process.arch,
      platform: process.platform,
      electron: process.versions.electron,
      disposableGalleryDataOnly: true,
    };
    try {
      fs.writeFileSync(reportPath, JSON.stringify(result, null, 2) + '\n');
    } catch (e) {
      console.error('Cannot write packaged smoke result', e);
      app.exit(1);
      return;
    }
    console.log('GALLERY_A2_PACKAGED_MAC_SMOKE ' + JSON.stringify(result));
    app.exit(ok ? 0 : 1);
  }
  const watchdog = setTimeout(
    () => finish(false, 'PACKAGED_MAC_RENDERER_TIMEOUT'), 70000
  );
  async function waitForReady() {
    const end = Date.now() + 25000;
    while (Date.now() < end) {
      const actual = await host.win.webContents.executeJavaScript(
        '({phase:document.body.dataset.galleryA2,' +
        'library:window.galleryA2State?.library,' +
        'history:window.galleryA2State?.history,' +
        'view:state.view,' +
        'selectedTab:document.querySelector(".tab.active")?.dataset.view,' +
        'visibleHeading:tabPages.discover.querySelector("h1")?.textContent,' +
        'visibleOffset:Math.abs(tabPages.discover.getBoundingClientRect().left-tabPagesViewport.getBoundingClientRect().left),' +
        'libraryInert:tabPages.library.inert,discoverInert:tabPages.discover.inert,' +
        'demo:demo.some(x=>x.id.startsWith("demo:")),' +
        'bridge:Object.keys(window.galleryStandalone||{}),' +
        'noRendererNode:typeof process==="undefined"})'
      );
      if (actual.phase === 'unavailable') {
        throw new Error('PACKAGED_MAC_DATA_BRIDGE_UNAVAILABLE');
      }
      if (actual.phase === 'ready') return actual;
      await new Promise(resolve => setTimeout(resolve, 200));
    }
    throw new Error('PACKAGED_MAC_NO_READY_RENDERER');
  }
  async function inspectNativeWindow() {
    return host.win.webContents.executeJavaScript(
      '({integrated:document.body.classList.contains("gallery-a2-integrated-window"),' +
      'mode:document.body.dataset.galleryNativeWindowMode,' +
      'bodyPadding:getComputedStyle(document.body).paddingTop,' +
      'radius:getComputedStyle(document.querySelector(".app")).borderTopLeftRadius,' +
      'headerDrag:getComputedStyle(document.querySelector(".top")).getPropertyValue("-webkit-app-region"),' +
      'searchDrag:getComputedStyle(document.getElementById("search")).getPropertyValue("-webkit-app-region"),' +
      'layout:(()=>{const top=document.querySelector(".top").getBoundingClientRect();'+
      'const navEl=document.querySelector(".top .tabs");const nav=navEl.getBoundingClientRect();'+
      'const setting=document.getElementById("settings").getBoundingClientRect();'+
      'return {headerHeight:top.height,brandHidden:getComputedStyle(document.querySelector(".top .brand")).display==="none",'+
      'navCenter:(nav.left+nav.right)/2,rightGap:innerWidth-setting.right,'+
      'iconOnly:getComputedStyle(navEl.querySelector(".tab-label-wrap>span")).maxWidth==="0px"};})(),'+
      'bounds:(()=>{const r=document.querySelector(".app").getBoundingClientRect();return [r.x,r.y,r.width,r.height]})(),' +
      'viewport:[innerWidth,innerHeight]})'
    );
  }
  function assertNativeWindow(actual, expectedMode) {
    if (!actual.integrated || actual.mode !== expectedMode ||
        actual.bodyPadding !== '0px' || actual.radius !== '0px' ||
        actual.headerDrag !== 'drag' || actual.searchDrag !== 'no-drag' ||
        actual.bounds.some(n=>!Number.isFinite(n)) ||
        Math.abs(actual.bounds[0]) >= 1 || Math.abs(actual.bounds[1]) >= 1 ||
        Math.abs(actual.bounds[2]-actual.viewport[0]) >= 2 ||
        Math.abs(actual.bounds[3]-actual.viewport[1]) >= 2 ||
        !actual.layout.brandHidden || !actual.layout.iconOnly ||
        Math.abs(actual.layout.headerHeight-70)>1 ||
        Math.abs(actual.layout.navCenter-actual.viewport[0]/2)>1 ||
        Math.abs(actual.layout.rightGap-14)>1 ||
        (expectedMode !== 'fullscreen' &&
         (host.win.getWindowButtonPosition?.()?.x !== 14 ||
          host.win.getWindowButtonPosition?.()?.y !== 28))) {
      throw new Error('PACKAGED_MAC_NATIVE_INTEGRATED_WINDOW_MISMATCH_' +
        expectedMode + '_' + JSON.stringify(actual));
    }
  }
  async function waitNativeWindow(mode) {
    const until = Date.now() + 12000;
    let last;
    while (Date.now() < until) {
      last = await inspectNativeWindow();
      if (last.mode === mode) {
        assertNativeWindow(last, mode);
        return last;
      }
      await new Promise(resolve => setTimeout(resolve, 200));
    }
    throw new Error('PACKAGED_MAC_WINDOW_MODE_TIMEOUT_' + mode +
      '_' + JSON.stringify({renderer:last,native:{
        maximized:host.win.isMaximized(),
        fullScreen:host.win.isFullScreen(),
        bounds:host.win.getBounds()
      }}));
  }
  async function nativeTransition(event, action) {
    const win = host.win;
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        win.removeListener(event, complete);
        reject(new Error('PACKAGED_MAC_NATIVE_EVENT_TIMEOUT_' + event));
      }, 12000);
      const complete = () => { clearTimeout(timer); resolve(); };
      win.once(event, complete);
      try { action(); } catch (error) {
        clearTimeout(timer);
        win.removeListener(event, complete);
        reject(error);
      }
    });
  }
  try {
    await new Promise((resolve, reject) => {
      host.win.webContents.once('did-finish-load', resolve);
      host.win.webContents.once('did-fail-load', (_event, code, message) =>
        reject(new Error('PACKAGED_MAC_DID_FAIL_LOAD_' + code + '_' + message))
      );
    });
    const first = await waitForReady();
    if (first.library !== 0 || first.history !== 0 || first.demo !== false ||
        first.view !== 'discover' || first.selectedTab !== 'discover' ||
        first.visibleHeading !== 'Discover' || !Number.isFinite(first.visibleOffset) || first.visibleOffset >= 2 ||
        first.libraryInert !== true || first.discoverInert !== false ||
        first.noRendererNode !== true ||
        JSON.stringify(first.bridge) !== JSON.stringify(['readSnapshot'])) {
      throw new Error('PACKAGED_MAC_INITIAL_CONTRACT_MISMATCH');
    }
    // Confirm stable search-field geometry across a real open/close in the
    // packaged macOS titlebar. Width-layout animations can stutter while
    // macOS recomputes draggable regions; the isolated renderer uses a
    // fixed-width clipped reveal, retaining original timing/reduced motion.
    const searchGeometry = async () => host.win.webContents.executeJavaScript(
      '({expanded:document.getElementById("search").getAttribute("aria-expanded"),' +
      'width:document.getElementById("header-search-field").getBoundingClientRect().width,' +
      'cssWidth:getComputedStyle(document.getElementById("header-search-field")).width,' +
      'padding:getComputedStyle(document.getElementById("header-search-field")).padding,' +
      'transition:getComputedStyle(document.getElementById("header-search-field")).transitionProperty,' +
      'clipPath:getComputedStyle(document.getElementById("header-search-field")).clipPath,' +
      'reducedMotion:window.matchMedia("(prefers-reduced-motion: reduce)").matches,' +
      'drag:getComputedStyle(document.getElementById("header-search-field")).getPropertyValue("-webkit-app-region"),' +
      'navRight:document.querySelector(".top .tabs").getBoundingClientRect().right,' +
      'capsuleLeft:(()=>{const s=document.getElementById("header-search");return s.getBoundingClientRect().right-parseFloat(getComputedStyle(s,"::before").width)})()})'
    );
    const closedSearch = await searchGeometry();
    // Require normal search animation OR proper reduced-motion suppression.
    // Always retain geometry, no animated width and native no-drag.
    const transitionParts = closedSearch.transition.split(',').map(v => v.trim());
    const correctMotion = closedSearch.reducedMotion
      ? closedSearch.transition === 'none'
      : transitionParts.includes('clip-path');
    if (closedSearch.expanded !== 'false' ||
        !correctMotion || transitionParts.includes('width') ||
        !/^inset\(/.test(closedSearch.clipPath) ||
        closedSearch.width <= 100 ||
        closedSearch.drag !== 'no-drag') {
      throw new Error('PACKAGED_MAC_SEARCH_REVEAL_CONTRACT_' + JSON.stringify(closedSearch));
    }
    await host.win.webContents.executeJavaScript('document.getElementById("search").click()');
    // Measure final capsule footprint only after 360ms reveal has finished.
    await new Promise(resolve => setTimeout(resolve, 420));
    const openedSearch = await searchGeometry();
    if (openedSearch.expanded !== 'true' ||
        Math.abs(openedSearch.width - closedSearch.width) >= 1 ||
        openedSearch.padding !== closedSearch.padding ||
        openedSearch.capsuleLeft - openedSearch.navRight < 8)
      throw new Error('PACKAGED_MAC_SEARCH_OPEN_GEOMETRY_' + JSON.stringify({closedSearch,openedSearch}));
    await host.win.webContents.executeJavaScript('document.getElementById("search").click()');
    const restoredSearch = await searchGeometry();
    if (restoredSearch.expanded !== 'false' ||
        Math.abs(restoredSearch.width - closedSearch.width) >= 1 ||
        restoredSearch.padding !== closedSearch.padding)
      throw new Error('PACKAGED_MAC_SEARCH_CLOSE_GEOMETRY_' + JSON.stringify({closedSearch,restoredSearch}));

    // Test the ACTUAL packaged native window, not only renderer state.
    // The full-bleed renderer never creates its own outer rounded cutouts;
    // floating corner clipping and Fill/tiling remain macOS-native.
    const normal = await waitNativeWindow('normal');
    // The test window MUST have been constructed at 820x550, not resized
    // after creation from the 1260x830 production default. macOS remembers
    // the native floating restore frame when a window is first zoomed.
    const floating = normal;
    const floatingBounds = host.win.getBounds();
    if (host.win.isMaximized() ||
        Math.abs(floatingBounds.width - 820) > 5 ||
        Math.abs(floatingBounds.height - 550) > 5) {
      throw new Error('PACKAGED_MAC_NO_INITIAL_FLOATING_WINDOW_' +
        JSON.stringify({ floatingBounds, maximized: host.win.isMaximized() }));
    }
    // Require a REAL native Fill/zoom and its return to the exact floating
    // frame. Do not mask failures with a manual setBounds() during restore.
    host.win.maximize();
    const filled = await waitNativeWindow('fill');
    const filledReported = host.win.isMaximized();
    if (!filledReported) throw new Error('PACKAGED_MAC_FILL_NOT_MAXIMIZED');
    host.win.unmaximize();
    await waitNativeWindow('normal');
    if (host.win.isMaximized())
      throw new Error('PACKAGED_MAC_UNMAXIMIZE_DID_NOT_CLEAR_ZOOM');
    const afterUnmaximize = host.win.getBounds();
    if (Math.abs(afterUnmaximize.width-floatingBounds.width)>5 ||
        Math.abs(afterUnmaximize.height-floatingBounds.height)>5) {
      throw new Error('PACKAGED_MAC_FILL_RESTORE_BOUNDS_MISMATCH_' +
        JSON.stringify({floatingBounds,afterUnmaximize}));
    }
    // True macOS fullscreen is distinct from Fill. Check the real transition
    // and brand/header clearance, then restore without losing UI/data.
    await nativeTransition('enter-full-screen', () => host.win.setFullScreen(true));
    const fullscreen = await waitNativeWindow('fullscreen');
    await nativeTransition('leave-full-screen', () => host.win.setFullScreen(false));
    const restored = await waitNativeWindow('normal');
    const before = fs.readFileSync(path.join(dataDir, 'gallery.sqlite'));
    // Physical Mac regression: full-document Cmd+R showed blank Discover and
    // empty toolbar icon circles for multiple frames. No navigation is allowed.
    await host.win.webContents.executeJavaScript(
      'window.galleryA2ReloadIdentity={token:"same-document"}');
    let reloadNavigations=0;
    const onReloadNavigation=()=>{reloadNavigations++;};
    host.win.webContents.on('did-start-navigation',onReloadNavigation);
    let reloadResult;
    try{reloadResult=await host.reload();}
    finally{host.win.webContents.removeListener('did-start-navigation',onReloadNavigation);}
    if(reloadResult!==true)throw new Error('PACKAGED_MAC_RELOAD_FAILED');
    const identity=await host.win.webContents.executeJavaScript(
      '({token:window.galleryA2ReloadIdentity?.token,'+
      'softReload:typeof window.galleryA2SoftReload,'+
      'discoverTitle:document.querySelector("[data-tab-page=discover] h1")?.textContent,'+
      'settingsIcon:Boolean(document.getElementById("settings").querySelector("svg")),'+
      'searchIcon:Boolean(document.getElementById("search").querySelector("svg"))})');
    if(reloadNavigations!==0||identity.token!=='same-document'||
       identity.softReload!=='function'||identity.discoverTitle!=='Discover'||
       !identity.settingsIcon||!identity.searchIcon)
      throw new Error('PACKAGED_A2_RELOAD_REMOUNTED_WINDOW_'+
        JSON.stringify({reloadNavigations,identity}));
    console.log('PACKAGED_A2_SAME_DOCUMENT_RELOAD_PASSED');
    const second = await waitForReady();
    const reloadedWindow = await waitNativeWindow('normal');
    if (second.phase !== 'ready' || second.library !== 0 ||
        second.history !== 0 || second.demo !== false ||
        second.view !== 'discover' || second.selectedTab !== 'discover' ||
        second.visibleHeading !== 'Discover' || !Number.isFinite(second.visibleOffset) || second.visibleOffset >= 2 ||
        second.libraryInert !== true || second.discoverInert !== false ||
        !before.equals(fs.readFileSync(path.join(dataDir, 'gallery.sqlite')))) {
      throw new Error('PACKAGED_MAC_RELOAD_OR_DATA_MISMATCH');
    }
    finish(true, 'PACKAGED_A2_EMPTY_GALLERY_RELOAD_AND_IPC_PASSED',
      { initial: first, reloaded: second, sameGalleryDatabaseBytes: true,
        nativeIntegratedWindow: {
          normal, floating, fillOrZoom:filled, filledReported,
          floatingBounds, afterUnmaximize,
          stableSearchFieldGeometry: true,
          fullscreen, restored, reloaded:reloadedWindow,
          nativeOuterCornersOwnedByMacOS:true
        } });
  } catch (error) {
    finish(false, String(error?.message || error));
  }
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
    // Only the CI packaged-GUI smoke starts at 820x550. A normal user launch
    // keeps the approved 1260x830 native window and all ordinary behavior.
    nativeSmokeWindow: Boolean(process.env.GALLERY_A2_PACKAGED_SMOKE_RESULT),
    // A packaged app reloads its embedded interface in place. Editable source
    // reload belongs to the separate DEVELOPMENT shell, not this package.
    onReload: async () => {},
  });
  // Attach before the host's microtask-scheduled first load completes.
  if (process.env.GALLERY_A2_PACKAGED_SMOKE_RESULT) {
    runPackagedSmoke(dataDir).catch(error => {
      console.error('Packaged native smoke failed:', error);
      app.exit(1);
    });
  }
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
