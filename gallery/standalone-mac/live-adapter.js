
/* A2 DEVELOPMENT-ONLY renderer adapter. App release HTML is unchanged.
 * No demo catalogue/history/downloads, streaming providers, mutations or
 * playback. Native data is bounded JSON supplied only by the secured preload.
 */
// Retain the approved Gallery card presentation, but never offer fictional
// playback/detail navigation for an actual Gallery-owned title.
function artCard(item) {
 const name=escapeHTML(item.name);
 return '<article class="poster-item"><div class="poster-button gallery-a2-noninteractive" role="group" aria-label="'
   +name+' — read-only title"><div class="poster" style="background:'
   +item.art+'"><span class="art-orb"></span><span class="poster-name">'
   +name+'</span></div><div class="poster-title">'+name+'</div><div class="meta">'
   +escapeHTML(item.status)+' · Details not connected</div></div></article>';
}
// Downloads are intentionally unavailable in this read-only vertical slice.
function downloads() {
 return pageHeader('Downloads','','','downloads')
   +'<section class="library-collection"><div class="search-empty">'
   +'Downloads are not connected in this standalone development build.'
   +'</div></section>';
}
(function setupA2NativeLibrary(){
 // This is the Mac-only integrated-window A2 renderer, not the browser release.
 // Let macOS clip native window corners; never leave an HTML desktop gutter.
 document.body.classList.add('gallery-a2-integrated-window');
 // Icon-only mode hides text visually, never semantically.
 for(const tab of document.querySelectorAll('.top .tabs>.tab')){
  const name=tab.dataset.view;
  if(name){const label=name.charAt(0).toUpperCase()+name.slice(1);
   tab.setAttribute('aria-label',label);tab.setAttribute('title',label);}
 }
 const notice=document.createElement('div');
 notice.id='gallery-a2-status';
 notice.className='gallery-a2-status';
 notice.setAttribute('role','status');
 notice.setAttribute('aria-live','polite');
 document.body.append(notice);
 function status(text,phase,library,history) {
  notice.textContent=text;
  document.body.dataset.galleryA2=phase;
  window.galleryA2State={phase:phase,library:library||0,history:history||0};
 }
 function liveHistory(item){
  if(!item||!Number.isSafeInteger(item.id)||item.id<1
      ||typeof item.mediaId!=='string'||typeof item.title!=='string'
      ||!Number.isFinite(item.episodeNumber)||item.episodeNumber<1)return null;
  const n=Math.max(1,Math.min(99999,Math.floor(item.episodeNumber)));
  const seconds=Number.isFinite(item.currentSeconds)?Math.max(0,item.currentSeconds):0;
  const duration=Number.isFinite(item.durationSeconds)&&item.durationSeconds>0
    ?Math.max(seconds,item.durationSeconds):Math.max(1,seconds);
  const date=typeof item.lastWatched==='string'&&/^\d{4}-\d{2}-\d{2}/.test(item.lastWatched)
    ?item.lastWatched.slice(0,10):'';
  return {id:'gallery-native-history-'+item.id,group:'native:'+item.mediaId,
   galleryId:null,installmentId:null,library:true,title:item.title,short:item.title,
   cover:whFallbackCover,last:date,dates:date?[date]:[],
   episodes:[{n:n,watched:item.completed===true,started:true,
     progressSeconds:Math.min(seconds,duration),duration:duration}],
   latestEpisode:n};
 }
 function liveMedia(item){
  if(!item||typeof item.id!=='string'||!item.id.trim()
   ||typeof item.title!=='string'||!item.title.trim())return null;
  return {id:item.id,name:item.title,
    art:'linear-gradient(145deg,#334451,#697b88 55%,#a4aeb8)',
    episodes:Number.isFinite(item.totalEpisodes)?item.totalEpisodes:0,
    status:item.status||'Status unavailable',lang:'Unavailable',
    tags:[],blurb:item.description||''};
 }
 // A2-only, same-document data refresh. Packaged source is immutable:
 // Cmd+R must not tear down the native renderer or expose empty template
 // chrome. The editable development shell still rebuilds source on reload.
 let refreshGeneration=0;
 function refreshA2NativeView(){
  const generation=++refreshGeneration;
  // Retain original Discover-on-reload behavior without a browser navigation.
  // A2-only selected-file playback is a temporary route, not a catalogue
  // item. Clear it before the accepted same-document Cmd+R Discover reset.
  if(state.playback?.galleryA2Local){
   state.playback=null;
   window.galleryA2LocalSelection=null;
  }
  state.view='discover';
  updateActiveTab('discover');
  render();
  snapTabTrack('discover');
  status('Gallery A2 · Reading Gallery-owned Library and Watch History…','loading',0,0);
  if(!window.galleryStandalone||typeof window.galleryStandalone.readSnapshot!=='function'){
   status('Gallery A2 · Secure local data bridge unavailable. No sample data shown.','unavailable',0,0);
   return Promise.resolve(false);
  }
  return window.galleryStandalone.readSnapshot({limit:40}).then(function(answer){
   if(generation!==refreshGeneration)return false;
   if(!answer||answer.ok!==true||!answer.snapshot||
     answer.snapshot.contract!=='gallery.snapshot.v1'||
     !Array.isArray(answer.snapshot.library)||!Array.isArray(answer.snapshot.watchHistory)||
     answer.snapshot.library.length>100||answer.snapshot.watchHistory.length>100) {
    throw Error('INVALID_SNAPSHOT');
   }
   const media=answer.snapshot.library.map(liveMedia);
   const history=answer.snapshot.watchHistory.map(liveHistory);
   if(media.some(x=>x===null)||history.some(x=>x===null))throw Error('INVALID_RECORD');
   demo.splice(0,demo.length,...media);
   whRecords=history;
   render();
   status('Gallery A2 · Local read-only data · '+media.length+' titles · '
     +history.length+' visible history entries · Open a local video with Cmd+O',
     'ready',media.length,history.length);
   return true;
  }).catch(function(){
   if(generation!==refreshGeneration)return false;
   demo.splice(0,demo.length);
   whRecords=[];
   render();
   status('Gallery A2 · Data unavailable. No demo records shown.','unavailable',0,0);
   return false;
  });
 }
 // Existing trusted snapshot bridge only: no new renderer IPC or network.
 window.galleryA2SoftReload=()=>refreshA2NativeView();
 void refreshA2NativeView();
})();
