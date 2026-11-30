'use strict';
const {contextBridge,ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('galleryOfflineDiagnostic',Object.freeze({
  check:()=>ipcRenderer.invoke('gallery-diagnostic:check-installed:v1'),
}));
