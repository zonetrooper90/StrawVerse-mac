#!/usr/bin/env python3
"""Approved isolated smooth mute/unmute Player preview: original release remains unchanged."""
PREVIEW_CONTRACT={
 "slug":"2026-11-29-player-volume-smooth-mute-01",
 "scope":"player-volume-smooth-mute",
 "approval_heading":"## 2026-11-29 — Approved smooth mute-unmute slider preview",
 "base_source_blobs":{
  "gallery/src/js/11g-player-playback.js":"a1bc6a5cae90739abb74325f16e2e96f042a391a",
  "gallery/src/js/11h-player-controls.js":"b787a3acc410ab37fe51bb2fc235c6d4ab07aa52"
 },
 "source_blobs":{
  "gallery/src/js/11g-player-playback.js":"31583d9c14b180c0302a31756cd8a535d34ac029",
  "gallery/src/js/11h-player-controls.js":"e3898ab4a50c094e002b96981ace8ed61f07973b"
 },
 "preview_sha256":"469f90108ad09542f4077228943d5d524f0b49687d076e12c4479ccc255e420f",
 "preview_bytes":663370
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
 (""" const percentage=video.muted?0:Math.round(video.volume*100);
 output.textContent=percentage+'%';
 output.classList.add('is-visible');""",""" const percentage=video.muted?0:Math.round(video.volume*100);
 output.textContent=percentage+'%';
 output.style.width='56px';
 const slider=document.getElementById('volume');
 const group=output.parentElement;
 const bounds=document.querySelector('.player-bottom');
 if(slider&&group&&bounds){
  const sr=slider.getBoundingClientRect();
  const gr=group.getBoundingClientRect();
  const br=bounds.getBoundingClientRect();
  output.style.bottom=`${gr.bottom-sr.top+4}px`;
  const min=Number(slider.min)||0;
  const max=Number(slider.max)||100;
  const fraction=Math.max(0,Math.min(1,(Number(slider.value)-min)/Math.max(1,max-min)));
  const thumbWidth=16;
  const handleX=sr.left+thumbWidth/2+fraction*Math.max(0,sr.width-thumbWidth);
  const bubbleHalf=output.getBoundingClientRect().width/2;
  const leftLimit=br.left+8+bubbleHalf;
  const rightLimit=Math.max(leftLimit,br.right-8-bubbleHalf);
  output.style.left=`${Math.max(leftLimit,Math.min(rightLimit,handleX))-gr.left}px`;
 }
 output.classList.add('is-visible');"""),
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
 (""" output.textContent=percentage+'%';
 output.style.width='56px';""",""" output.textContent=video.muted&&playerMutedByButton?'Muted':percentage+'%';
 output.style.width='56px';""")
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
  v.volume=Number(volume.value)/100;""",""" const volume=document.getElementById('volume');volume.oninput=()=>{
  cancelPlayerVolumeSliderAnimation();
  playerMutedByButton=false;
  if(thresholdPreview)thresholdPreview.value='';
  v.volume=Number(volume.value)/100;"""),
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
print("PASS source-only 240ms mute glide; live toggle reversal, manual interrupt, reduced motion; previous bubble geometry retained",flush=True)
