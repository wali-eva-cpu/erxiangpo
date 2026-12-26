# 免打包路线：PWA / Edge 应用

给瓦力的 HTML 页面加这几行 `<head>`，Chrome/Edge 打开后右上角「安装为应用 / 创建快捷方式」，桌面就多一个独立窗口图标（不带浏览器地址栏）。

```html
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0b0b0c">
<meta name="application-name" content="我的世界">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<link rel="manifest" href="data:application/manifest+json,%7B%22name%22%3A%22%E6%88%91%E7%9A%84%E4%B8%96%E7%95%8C%22%2C%22start_url%22%3A%22.%22%2C%22display%22%3A%22standalone%22%2C%22background_color%22%3A%22%230b0b0c%22%2C%22theme_color%22%3A%22%230b0b0c%22%7D">
```

- 现成批量套头脚本：`/home/user/Doubao/chats/38447226041612034/16_账/_pwa.py`（幂等，重复套不叠加）。
- 只发线上网页时能用；要离线、要拷给别人的 `.exe` 还是走 Electron。
