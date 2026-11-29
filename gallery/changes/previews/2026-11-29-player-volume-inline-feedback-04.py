#!/usr/bin/env python3
"""Approved isolated smooth mute/unmute Player preview: original release remains unchanged."""
PREVIEW_CONTRACT={
 "slug":"2026-11-29-player-volume-inline-feedback-04",
 "scope":"player-volume-inline-feedback",
 "approval_heading":"## 2026-11-29 — Approved compact inline Player volume feedback preview",
 "base_source_blobs":{
  "gallery/src/js/11g-player-playback.js":"a1bc6a5cae90739abb74325f16e2e96f042a391a",
  "gallery/src/js/11h-player-controls.js":"b787a3acc410ab37fe51bb2fc235c6d4ab07aa52",
  "gallery/src/styles/26-player-icons-and-timelines.css":"b5d3e396b46d570445de29f3b986303f6278faa0"
 },
 "source_blobs":{
  "gallery/src/js/11g-player-playback.js":"f618e7181e06ca5433f1cbc2a76a27121d325143",
  "gallery/src/js/11h-player-controls.js":"0fb9048b6c518be8ca695864c1b334a461991aed",
  "gallery/src/styles/26-player-icons-and-timelines.css":"7c83799f8f4e09f2afb1ea31888d82178935d639"
 },
 "preview_sha256":"2eb0e4a6d04b5a0c78b1fd312e2ddb221bc8478219654c5b2f99927c3716dc04",
 "preview_bytes":663498
}
from pathlib import Path
import hashlib
blob=lambda b:hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def patch(path,changes):
 src=Path(path); before=src.read_bytes()
 assert blob(before)==PREVIEW_CONTRACT["base_source_blobs"][path],"Canonical fragment drift: "+path
 after=before
 for old,new in changes:
  old,new=old.encode("utf-8"),new.encode("utf-8")
  assert after.count(old)==1,"Exact patch anchor drift: "+path
  after=after.replace(old,new,1)
 assert blob(after)==PREVIEW_CONTRACT["source_blobs"][path],"Patched source hash mismatch: "+path
 src.write_bytes(after)
 assert src.read_bytes()==after,"Readback failed: "+path

patch("gallery/src/js/11g-player-playback.js",[
 ("""let playerLastAudibleVolume=(playerSessionVolume>0?playerSessionVolume:GALLERY_INITIAL_VOLUME)/100;""","""let playerLastAudibleVolume=(playerSessionVolume>0?playerSessionVolume:GALLERY_INITIAL_VOLUME)/100;
let playerMutedByButton=Boolean(playerSessionMuted);
let playerVolumeSliderAnimation=null;
function cancelPlayerVolumeSliderAnimation(){
 if(!playerVolumeSliderAnimation)return;
 cancelAnimationFrame(playerVolumeSliderAnimation.frame);
 playerVolumeSliderAnimation=null;
}
function animatePlayerVolumeSlider(video,target){
 const slider=document.getElementById('volume');
 cancelPlayerVolumeSliderAnimation();
 if(!slider)return;
 target=Math.max(0,Math.min(100,target));
 const from=Number(slider.value);
 if(window.matchMedia('(prefers-reduced-motion: reduce)').matches||Math.abs(from-target)<.5){
  slider.value=String(Math.round(target));
  showPlayerVolumeFeedback(video);
  return;
 }
 const motion={frame:0,started:null};
 playerVolumeSliderAnimation=motion;
 const tick=now=>{
  if(playerVolumeSliderAnimation!==motion)return;
  if(!sfPlayerOwnsVideo(video)||!slider.isConnected){cancelPlayerVolumeSliderAnimation();return;}
  if(motion.started===null)motion.started=now;
  const fraction=Math.min(1,(now-motion.started)/240);
  const eased=fraction<.5?4*fraction*fraction*fraction:1-Math.pow(-2*fraction+2,3)/2;
  slider.value=String(Math.round(from+(target-from)*eased));
  showPlayerVolumeFeedback(video);
  if(fraction<1)motion.frame=requestAnimationFrame(tick);
  else playerVolumeSliderAnimation=null;
 };
 motion.frame=requestAnimationFrame(tick);
}"""),
 ("""  slider.value=String(Math.round(video.volume*100));
  slider.setAttribute('aria-valuetext',`${Math.round(video.volume*100)} percent${video.muted?' (muted)':''}`);""","""  if(!playerVolumeSliderAnimation)slider.value=String(video.muted?0:Math.round(video.volume*100));
  slider.setAttribute('aria-valuetext',video.muted&&playerMutedByButton?'Muted':`${video.muted?0:Math.round(video.volume*100)} percent`);"""),
 (""" output.textContent=percentage+'%';""",""" output.textContent=video.muted&&playerMutedByButton?'Muted':percentage+'%';""")
])
patch("gallery/src/js/11h-player-controls.js",[
 (""" clearTimeout(playerVolumeFeedbackTimer);playerVolumeFeedbackTimer=null;
 sfPlayerDemoStop();""",""" clearTimeout(playerVolumeFeedbackTimer);playerVolumeFeedbackTimer=null;
 cancelPlayerVolumeSliderAnimation();
 sfPlayerDemoStop();"""),
 ("""function initializePlayer(){
 sfPlayerDemoStop();sfPlayerReleaseBrowserVideo();""","""function initializePlayer(){
 cancelPlayerVolumeSliderAnimation();
 playerMutedByButton=Boolean(playerSessionMuted);
 sfPlayerDemoStop();sfPlayerReleaseBrowserVideo();"""),
 ("""  const percentage=Number(thresholdPreview.value);
  v.volume=percentage/100;""","""  const percentage=Number(thresholdPreview.value);
  cancelPlayerVolumeSliderAnimation();
  playerMutedByButton=false;
  v.volume=percentage/100;"""),
 (""" const volume=document.getElementById('volume');volume.oninput=()=>{
  if(thresholdPreview)thresholdPreview.value='';
  v.volume=Number(volume.value)/100;""",""" const volume=document.getElementById('volume');
 let volumeGestureStart=null;
 const captureVolumeStart=()=>{volumeGestureStart=v.volume>0?v.volume:playerLastAudibleVolume;};
 const clearVolumeStart=()=>{volumeGestureStart=null;};
 const retainZeroRestore=()=>{
  // The range's final input may follow pointerup/keyup; preserve the start.
  if(Number(volume.value)===0&&volumeGestureStart>0)playerLastAudibleVolume=volumeGestureStart;
 };
 on(volume,'pointerdown',captureVolumeStart);
 on(volume,'pointerup',retainZeroRestore);
 on(volume,'pointercancel',retainZeroRestore);
 on(volume,'keydown',e=>{
  if(volumeGestureStart===null&&['ArrowDown','ArrowLeft','ArrowUp','ArrowRight','Home','End','PageDown','PageUp'].includes(e.key))captureVolumeStart();
 });
 on(volume,'keyup',retainZeroRestore);
 on(volume,'blur',()=>{retainZeroRestore();clearVolumeStart();});
 volume.oninput=()=>{
  cancelPlayerVolumeSliderAnimation();
  playerMutedByButton=false;
  if(thresholdPreview)thresholdPreview.value='';
  v.volume=Number(volume.value)/100;"""),
 ("""  v.muted=v.volume===0;
  rememberGalleryPlayerVolume(v);
  updatePlayerVolumeIcon(v);""","""  v.muted=v.volume===0;
  rememberGalleryPlayerVolume(v);
  if(v.volume===0&&volumeGestureStart>0)playerLastAudibleVolume=volumeGestureStart;
  updatePlayerVolumeIcon(v);"""),
 (""" document.getElementById('mute').onclick=()=>{
  if(v.muted||v.volume===0){
   if(v.volume===0)v.volume=playerLastAudibleVolume>0?playerLastAudibleVolume:GALLERY_INITIAL_VOLUME/100;
   v.muted=false;
  }else{
   playerLastAudibleVolume=v.volume;
   v.muted=true;
  }
  rememberGalleryPlayerVolume(v);
  updatePlayerVolumeIcon(v);
  showPlayerVolumeFeedback(v);
 };""",""" document.getElementById('mute').onclick=()=>{
  if(v.muted||v.volume===0){
   if(v.volume===0)v.volume=playerLastAudibleVolume>0?playerLastAudibleVolume:GALLERY_INITIAL_VOLUME/100;
   v.muted=false;
   playerMutedByButton=false;
  }else{
   playerLastAudibleVolume=v.volume;
   v.muted=true;
   playerMutedByButton=true;
  }
  rememberGalleryPlayerVolume(v);
  animatePlayerVolumeSlider(v,v.muted?0:Math.round(v.volume*100));
  updatePlayerVolumeIcon(v);
  showPlayerVolumeFeedback(v);
 };""")
])

patch("gallery/src/styles/26-player-icons-and-timelines.css",[
 ("""/* Show the actual volume temporarily without affecting the control grid. */
.player-controls .controls-left{position:relative}
.player-volume-feedback{
 position:absolute;z-index:5;left:50%;bottom:calc(100% + 10px);
 display:block;min-width:42px;padding:5px 8px;box-sizing:border-box;
 border:1px solid rgba(255,255,255,.20);border-radius:8px;
 background:rgba(17,17,21,.82);color:#faf8fc;
 font-size:12px;font-weight:650;font-variant-numeric:tabular-nums;
 text-align:center;line-height:1.25;white-space:nowrap;
 box-shadow:0 6px 18px rgba(0,0,0,.32);pointer-events:none;
 opacity:0;transform:translateX(-50%);
 transition:opacity 150ms ease
}
.player-volume-feedback.is-visible{opacity:1}
@media(prefers-reduced-motion:reduce){.player-volume-feedback{transition:none!important}}""","""/* Compact inline feedback: numbers stay beside the slider, not over the video. */
.player-controls .controls-left{position:relative}
.player-volume-feedback{
 position:static;z-index:auto;display:block;flex:0 0 46px;width:46px;min-width:0;
 box-sizing:border-box;padding:0;border:0;background:transparent;color:#faf8fc;
 font-size:11px;font-weight:650;font-variant-numeric:tabular-nums;
 text-align:right;line-height:1.25;white-space:nowrap;
 box-shadow:none;pointer-events:none;opacity:0;transform:none;
 transition:opacity 150ms ease
}
.player-volume-feedback.is-visible{opacity:1}
@media(max-width:720px){.player-controls .controls-left .player-volume-feedback{flex-basis:40px;width:40px;font-size:10px}}
@media(max-width:570px){.player-controls .controls-left .player-volume-feedback{display:none}}
@media(prefers-reduced-motion:reduce){.player-volume-feedback{transition:none!important}}""")
])
print("PASS pointerup/keyup preserve pre-drag volume until zero input; right-anchored percent and mute glide preserved",flush=True)
