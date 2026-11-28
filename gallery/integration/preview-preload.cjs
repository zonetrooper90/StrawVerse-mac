'use strict';

const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('gallerySnapshot', Object.freeze({
  read: (limit = 40) => ipcRenderer.invoke('gallery:read-snapshot:v1', { limit }),
}));
