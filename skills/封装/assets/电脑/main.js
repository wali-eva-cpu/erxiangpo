// Electron 壳最小模板：把 www/index.html 装进独立窗口
const { app, BrowserWindow, shell } = require('electron');
const path = require('path');

const WIN_W = 540, WIN_H = 960;           // 窗口尺寸（按页面比例改）
const TITLE_FALLBACK = '我的世界';

function createWindow() {
  const win = new BrowserWindow({
    width: WIN_W,
    height: WIN_H,
    title: TITLE_FALLBACK,
    autoHideMenuBar: true,
    backgroundColor: '#0b0b0c',
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true
    }
  });
  win.loadFile(path.join(__dirname, 'www', 'index.html'));
  // 外链走系统浏览器，不在壳里乱跳
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:/i.test(url)) shell.openExternal(url);
    return { action: 'deny' };
  });
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
