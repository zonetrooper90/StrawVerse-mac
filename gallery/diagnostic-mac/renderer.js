'use strict';
const button=document.getElementById('choose');
const status=document.getElementById('status');
const result=document.getElementById('result');
button.addEventListener('click',async()=>{
  button.disabled=true;
  result.style.display='none';
  status.textContent='Select a disposable database copy in the Finder dialog.';
  try {
    const r=await window.galleryOfflineDiagnostic.choose();
    if(r?.ok){
      document.getElementById('anime').textContent=String(r.anime);
      document.getElementById('history').textContent=String(r.history);
      document.getElementById('progress').textContent=String(r.withProgress);
      result.style.display='block';
      status.textContent='Compatible: read-only snapshot succeeded. The temporary copy was deleted.';
    }else if(r?.code==='CANCELLED'){
      status.textContent='Cancelled. No database changes were made.';
    }else{
      status.textContent='Unable to read this copy safely ('+String(r?.code||'ERROR')+'). No database changes were made.';
    }
  }catch{
    status.textContent='The offline diagnostic could not complete. No database changes were made.';
  }finally{button.disabled=false;}
});
