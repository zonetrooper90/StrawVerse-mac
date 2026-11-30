'use strict';
// A single bounded read-only contract; no raw ipcRenderer or file paths.
const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('galleryStandalone', Object.freeze({
  readSnapshot: request => ipcRenderer.invoke('gallery:standalone:snapshot:v1', request),
}));
