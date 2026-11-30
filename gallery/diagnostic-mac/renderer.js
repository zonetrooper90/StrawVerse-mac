'use strict';
const button=document.getElementById('choose');
const status=document.getElementById('status');
const result=document.getElementById('result');
button.addEventListener('click',async()=>{
  button.disabled=true;
  result.style.display='none';
  status.textContent='Locating StrawVerse and checking its library safely…';
  try {
    const r=await window.galleryOfflineDiagnostic.check();
    if(r?.ok){
      document.getElementById('anime').textContent=String(r.anime);
      document.getElementById('history').textContent=String(r.history);
      document.getElementById('progress').textContent=String(r.withProgress);
      result.style.display='block';
      status.textContent='Compatible: read-only snapshot succeeded. The temporary copy was deleted.';
    }else if(r?.code==='NOT_FOUND'){
      status.textContent='StrawVerse library not found in its usual Mac location. No files were changed.';
    }else{
      status.textContent='Unable to read your library safely ('+String(r?.code||'ERROR')+'). No database changes were made.';
    }
  }catch{
    status.textContent='The offline diagnostic could not complete. No database changes were made.';
  }finally{button.disabled=false;}
});
