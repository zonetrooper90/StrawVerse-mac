'use strict';
const {contextBridge,ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('galleryOfflineDiagnostic',Object.freeze({
  choose:()=>ipcRenderer.invoke('gallery-diagnostic:choose-copy:v1'),
}));
