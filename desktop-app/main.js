const { app, BrowserWindow, ipcMain, shell, safeStorage } = require("electron");
const path = require("path");
const Store = require("electron-store");

// electron-store persists to a local JSON file; token itself is encrypted
// at rest via Electron's safeStorage (OS keychain-backed) before saving.
const store = new Store();

let mainWindow;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1100,
    height: 750,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  const isDev = !app.isPackaged;
  mainWindow.loadURL(isDev ? "http://localhost:5173" : `file://${path.join(__dirname, "../dist/index.html")}`);
}

app.whenReady().then(createWindow);

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

app.on("activate", () => {
  if (BrowserWindow.getAllWindows().length === 0) createWindow();
});

// --- IPC bridge: renderer never touches Node/filesystem directly ---

ipcMain.handle("auth:saveToken", (_event, token) => {
  const encrypted = safeStorage.isEncryptionAvailable()
    ? safeStorage.encryptString(token).toString("base64")
    : token;
  store.set("authToken", encrypted);
  store.set("tokenEncrypted", safeStorage.isEncryptionAvailable());
});

ipcMain.handle("auth:getToken", () => {
  const encrypted = store.get("authToken");
  if (!encrypted) return null;
  if (store.get("tokenEncrypted") && safeStorage.isEncryptionAvailable()) {
    return safeStorage.decryptString(Buffer.from(encrypted, "base64"));
  }
  return encrypted;
});

ipcMain.handle("auth:clearToken", () => {
  store.delete("authToken");
});

ipcMain.handle("config:getApiBaseUrl", () => {
  return store.get("apiBaseUrl") || "http://localhost:8000";
});

ipcMain.handle("config:setApiBaseUrl", (_event, url) => {
  store.set("apiBaseUrl", url);
});

ipcMain.handle("shell:openExternal", (_event, url) => {
  shell.openExternal(url);
});
