# cduyzh Mac 工具集

[English](README.md) · [中文站点](https://apps.cduyzh.top/zh.html) · [English site](https://apps.cduyzh.top/)

[cduyzh](https://www.cduyzh.top/) 开发的 macOS 原生应用。

| 应用 | 功能 | 入口 |
| --- | --- | --- |
| iScreenshot 极速截屏 | 滚动长截图、截图标注和系统声音录屏 | [产品页](https://apps.cduyzh.top/iScreenshot/zh.html) · [GitHub（SnapScreen）](https://github.com/cduyzh/SnapScreen) |
| iTrans 极译 AI | 用 Google、DeepSeek 或本地 Magpie 网关/Codex CLI 翻译选中文字 | [产品页](https://apps.cduyzh.top/iTrans/zh.html) · [GitHub](https://github.com/cduyzh/iTrans) |
| ProcessLens 进程监视器 | 查看 CPU、内存、网络和端口占用 | [GitHub](https://github.com/cduyzh/ProcessLens) |
| DiskSweep 磁盘清理大师 | 查找大文件和重复文件，将不需要的文件移到废纸篓 | [GitHub](https://github.com/cduyzh/DiskSweep) |
| MenuBarTidy 菜单栏管家 | 隐藏和展开菜单栏图标 | [GitHub](https://github.com/cduyzh/MenuBarTidy) |
| WallpaperLoop 动态壁纸 | 为不同显示器设置视频和照片壁纸，按时间切换 | [GitHub](https://github.com/cduyzh/WallpaperLoop) |
| MediaSaver 媒体收藏家 | 保存视频，制作实况照片或 GIF | [GitHub](https://github.com/cduyzh/MediaSaver) |
| TouchFlow 触控流 | 用触控板手势给窗口分屏、切换桌面 | 项目页暂未公开 |

## 编辑与预览

使用 Node.js 24。项目没有 npm 依赖。

```sh
npm run check
npm run preview
```

预览服务从 `dist/` 提供页面，并在终端输出访问地址。只生成静态文件时可运行 `npm run build`。双语文案和应用链接在 [`content/apps.json`](content/apps.json)，共用的页面模板在 [`src/render.mjs`](src/render.mjs)，颜色、字号和布局在 [`styles.css`](styles.css)。

## 自动发布

GitHub Actions 校验拉取请求，将 `main` 上通过检查的预渲染产物打包为 `portal-<commit>` Release。腾讯云定时检查 Release，验证压缩包后切换线上版本，再检查实际响应。产品子站分别发布。查看部署状态和回滚命令见[发布手册](docs/deployment.md)。

英文首页使用 `/`，简体中文使用 `/zh.html`，旧英文入口 `/en.html` 跳转到 `/`。构建会生成静态 HTML、语言标记、JSON-LD、门户 sitemap 和文本索引。`robots.txt` 同时指向两个产品子站的 sitemap。关键词分配与搜索表现的跟踪方式见 [SEO 与 GEO 说明](docs/seo-geo.md)。
