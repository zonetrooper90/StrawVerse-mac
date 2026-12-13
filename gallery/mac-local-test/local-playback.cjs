'use strict';
// A2-only, user-selected read-only local video streamed to the trusted Gallery
// renderer through a loopback listener. No public network or filesystem IPC.
// The file path never enters renderer JavaScript. No server starts on launch.
const fs=require('node:fs');
const path=require('node:path');
const http=require('node:http');
const crypto=require('node:crypto');
const TYPES=Object.freeze({'.mp4':'video/mp4','.m4v':'video/mp4','.mov':'video/quicktime',
 '.webm':'video/webm','.ogv':'video/ogg'});
function install({electron,win,allowMediaUrl}){
 if(!electron?.dialog||typeof allowMediaUrl!=='function')
  throw new TypeError('Gallery A2 local playback requires its trusted host');
 // Never dereference win.webContents in the destroyed-window callback.
 const contents=win.webContents;
 let selected=null,server=null,activeUrl=null,uiInstalled=false,choosing=false;
 const deny=(res,status,reason,extra={})=>{
  const body=reason||'Not available';
  res.writeHead(status,{'Content-Type':'text/plain; charset=utf-8',
   'Content-Length':String(Buffer.byteLength(body)),
   'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',...extra});
  res.end(body);
 };
 const onRequest=(req,res)=>{
  const current=selected, url=activeUrl;
  if(!current||!url)return deny(res,404,'Not available');
  const endpoint=new URL(url);
  if(req.headers.host!==endpoint.host||req.url!==endpoint.pathname)
   return deny(res,404,'Not available');
  // file:// parent sends an absent or null Origin. Never authorize other sites.
  if(req.headers.origin&&req.headers.origin!=='null')
   return deny(res,403,'Forbidden');
  if(!['GET','HEAD','OPTIONS'].includes(req.method))
   return deny(res,405,'Method not allowed',{Allow:'GET, HEAD, OPTIONS'});
  const cors={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Range',
   'Access-Control-Allow-Methods':'GET, HEAD, OPTIONS'};
  if(req.method==='OPTIONS'){
   res.writeHead(204,{...cors,'Cache-Control':'no-store'});return res.end();
  }
  let stat;
  try{stat=fs.statSync(current.path);}catch{return deny(res,404,'Unavailable',cors);}
  if(!stat.isFile()||stat.size!==current.size||stat.dev!==current.dev||
     stat.ino!==current.ino||stat.mtimeMs!==current.mtimeMs)
   return deny(res,409,'Changed media',cors);
  const size=stat.size;let start=0,end=size-1,status=200;
  const range=req.headers.range;
  if(range){
   const match=/^bytes=(\d*)-(\d*)$/.exec(range);
   if(!match||(!match[1]&&!match[2]))
    return deny(res,416,'Range unavailable',{...cors,'Content-Range':'bytes */'+size});
   if(!match[1]){
    const suffix=Number(match[2]);
    if(!Number.isSafeInteger(suffix)||suffix<=0)
     return deny(res,416,'Range unavailable',{...cors,'Content-Range':'bytes */'+size});
    start=Math.max(0,size-suffix);
   }else{
    start=Number(match[1]);
    if(!Number.isSafeInteger(start)||start>=size)
     return deny(res,416,'Range unavailable',{...cors,'Content-Range':'bytes */'+size});
    if(match[2]){
     end=Number(match[2]);
     if(!Number.isSafeInteger(end)||end<start)
      return deny(res,416,'Range unavailable',{...cors,'Content-Range':'bytes */'+size});
     end=Math.min(end,size-1);
    }
   }
   status=206;
  }
  const headers={...cors,'Content-Type':current.mime,
   'Content-Length':String(end-start+1),'Accept-Ranges':'bytes',
   'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'};
  if(status===206)headers['Content-Range']='bytes '+start+'-'+end+'/'+size;
  if(process.env.GALLERY_A2_PACKAGED_SMOKE_RESULT)
   console.log('GALLERY_A2_LOOPBACK_MEDIA_REQUEST',JSON.stringify({
    method:req.method,status,hasRange:Boolean(range),bytes:end-start+1}));
  res.writeHead(status,headers);
  if(req.method==='HEAD')return res.end();
  const stream=fs.createReadStream(current.path,{start,end});
  stream.on('error',()=>{if(!res.destroyed)res.destroy();});
  res.on('close',()=>stream.destroy());
  stream.pipe(res);
 };
 const stopServer=()=>{
  // Clear the private session's exact-URL allowlist before stopping serving.
  if(activeUrl){allowMediaUrl(null);activeUrl=null;}
  const old=server;server=null;selected=null;
  if(old){try{old.closeAllConnections();old.close();}catch{}}
 };
 const startServer=async()=>{
  const listener=http.createServer(onRequest);
  listener.keepAliveTimeout=1000;
  listener.on('clientError',(_error,socket)=>socket.destroy());
  await new Promise((resolve,reject)=>{
   const failed=error=>{listener.close();reject(error);};
   listener.once('error',failed);
   listener.listen(0,'127.0.0.1',()=>{listener.removeListener('error',failed);resolve();});
  });
  return listener;
 };
 // Native-only isolated video overlay is injected after the picker succeeds.
 const playerScript=String.raw`(()=>{
 if(window.galleryOpenLocalVideo)return;
 const css=document.createElement('style');css.textContent=
 '.gallery-local-player{position:fixed;inset:70px 0 0;background:var(--bg,#0a1014);'+
 'z-index:1900;display:flex;flex-direction:column;padding:22px;gap:14px;'+
 'color:var(--text,#eee)}'+
 '.gallery-local-player[hidden]{display:none!important}'+
 '.gallery-local-bar{display:flex;align-items:center;gap:16px;min-height:44px}'+
 '.gallery-local-bar button{background:var(--window,#202e34);color:inherit;'+
 'border:1px solid var(--line,#58646a);border-radius:8px;padding:9px 16px;cursor:pointer}'+
 '.gallery-local-name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'+
 '.gallery-local-player video{width:100%;height:100%;min-height:0;object-fit:contain;'+
 'background:#000;border-radius:8px}';
 document.head.append(css);
 const shell=document.createElement('section');shell.className='gallery-local-player';
 shell.hidden=true;shell.setAttribute('aria-label','Local video playback');
 const bar=document.createElement('div');bar.className='gallery-local-bar';
 const back=document.createElement('button');back.type='button';back.textContent='Back to Gallery';
 const name=document.createElement('strong');name.className='gallery-local-name';
 const video=document.createElement('video');video.controls=true;video.playsInline=true;
 video.crossOrigin='anonymous';video.preload='metadata';
 const message=document.createElement('span');message.setAttribute('role','status');
 message.textContent='Choose a local video from the View menu.';
 bar.append(back,name);shell.append(bar,video,message);document.body.append(shell);
 back.addEventListener('click',()=>{video.pause();video.removeAttribute('src');video.load();
  shell.hidden=true;});
 video.addEventListener('error',()=>{
  const code=video.error?.code;
  message.textContent=code===2?'Local video could not be read.':
   code===3?'Video decoding failed.':
   code===4?'Unable to play this file (codec or local-media loading blocked).':
   'Local video playback failed.';
 });
 window.galleryOpenLocalVideo=(url,title)=>{video.pause();video.src=url;
  name.textContent=title;shell.hidden=false;message.textContent=
  'Local file only · Playback progress is not saved yet.';video.load();};
 window.galleryLocalPlayerReady=true;
})()`;

 const inject=()=>contents.executeJavaScript(playerScript).catch(()=>{});
 async function choose(){
  if(choosing)return false;
  choosing=true;
  try{
   const result=await electron.dialog.showOpenDialog(win,{
    title:'Open a local video in Gallery',properties:['openFile'],
    filters:[{name:'Video files',extensions:['mp4','m4v','mov','webm','ogv']}]
   });
   if(result.canceled||result.filePaths.length!==1)return false;
   const file=fs.realpathSync(result.filePaths[0]);
   const mime=TYPES[path.extname(file).toLowerCase()];
   const stat=fs.statSync(file);
   if(!mime||!stat.isFile()||stat.size<1||stat.size>32*1024**3)
    throw new Error('UNSUPPORTED_OR_OVERSIZED_LOCAL_VIDEO');
   stopServer();
   selected={path:file,mime,size:stat.size,dev:stat.dev,ino:stat.ino,mtimeMs:stat.mtimeMs};
   try{
    server=await startServer();
    const port=server.address().port;
    activeUrl='http://127.0.0.1:'+port+'/media/'+crypto.randomBytes(24).toString('hex');
    allowMediaUrl(activeUrl);
    if(!uiInstalled){
     contents.on('did-finish-load',inject);
     win.on('closed',close);
     uiInstalled=true;
    }
    await inject();
    await contents.executeJavaScript('window.galleryOpenLocalVideo('+
     JSON.stringify(activeUrl)+','+JSON.stringify(path.basename(file))+')');
    return true;
   }catch(error){stopServer();throw error;}
  }finally{choosing=false;}
 }
 function close(){
  stopServer();
  if(uiInstalled){
   contents.removeListener('did-finish-load',inject);
   win.removeListener('closed',close);
   uiInstalled=false;
  }
 }
 return {choose,close};
}
module.exports={install};
