const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("desktop", {
  saveToken: (token) => ipcRenderer.invoke("auth:saveToken", token),
  getToken: () => ipcRenderer.invoke("auth:getToken"),
  clearToken: () => ipcRenderer.invoke("auth:clearToken"),
  getApiBaseUrl: () => ipcRenderer.invoke("config:getApiBaseUrl"),
  setApiBaseUrl: (url) => ipcRenderer.invoke("config:setApiBaseUrl", url),
  openExternal: (url) => ipcRenderer.invoke("shell:openExternal", url),
});
