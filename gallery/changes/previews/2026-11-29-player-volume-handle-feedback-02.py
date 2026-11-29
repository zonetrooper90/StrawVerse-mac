#!/usr/bin/env python3
"""Corrected isolated Gallery Player volume bubble handle-following, constant-width preview."""
PREVIEW_CONTRACT={
  "slug": "2026-11-29-player-volume-handle-feedback-02",
  "scope": "player-volume-handle-feedback",
  "approval_heading": "## 2026-11-29 — Approved Player volume percentage handle-following preview",
  "base_source_blobs": {
    "gallery/src/js/11g-player-playback.js": "a1bc6a5cae90739abb74325f16e2e96f042a391a"
  },
  "source_blobs": {
    "gallery/src/js/11g-player-playback.js": "890016837b6340fb17864ab6921a74b88c514b8a"
  },
  "preview_sha256": "7ff4ef697bf6fcdbef5cf7792838b8349c6b827825c20fa32629d4f3b9a90759",
  "preview_bytes": 661454
}
import hashlib
from pathlib import Path
src=Path("gallery/src/js/11g-player-playback.js")
before=src.read_bytes()
blob=lambda raw:hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
assert blob(before)==PREVIEW_CONTRACT["base_source_blobs"][str(src)],"Unexpected canonical Player playback script"
old=""" const percentage=video.muted?0:Math.round(video.volume*100);
 output.textContent=percentage+'%';
 output.classList.add('is-visible');"""
new=""" const percentage=video.muted?0:Math.round(video.volume*100);
 output.textContent=percentage+'%';
 output.style.width='56px';
 const slider=document.getElementById('volume');
 const group=output.parentElement;
 const bounds=document.querySelector('.player-bottom');
 if(slider&&group&&bounds){
  const sr=slider.getBoundingClientRect();
  const gr=group.getBoundingClientRect();
  const br=bounds.getBoundingClientRect();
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
 output.classList.add('is-visible');"""
old=old.encode("utf-8")
new=new.encode("utf-8")
assert before.count(old)==1,"Volume feedback anchor changed"
assert b" },1050);" in before and b"function showPlayerVolumeFeedback(video){" in before,"Volume feedback timer or handler changed"
after=before.replace(old,new,1)
assert blob(after)==PREVIEW_CONTRACT["source_blobs"][str(src)],"Unexpected source patch output"
src.write_bytes(after)
assert src.read_bytes()==after,"Source patch readback failed"
print("PASS constant 56px feedback width for 0-100%, handle-following, bounded positioning, canonical release unchanged",flush=True)
