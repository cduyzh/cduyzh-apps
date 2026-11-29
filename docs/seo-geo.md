# Mac 应用门户的 SEO 与 GEO

## 关键词与页面分工

这些词来自用户要完成的任务和产品公开说明。门户标题与正文覆盖应用目录和常见用途，产品页承接具体操作和下载。表中的词按搜索意图选取。当前缺少 Google Search Console 的站点查询数据，搜索量和排名待上线后用实测校准。

| 搜索意图 | 中文表达 | 英文表达 | 页面与依据 |
| --- | --- | --- | --- |
| 查找原生 Mac 工具 | Mac 原生工具集、Mac 应用目录 | native Mac apps, macOS utilities | [英文首页](https://apps.cduyzh.top/) · [中文首页](https://apps.cduyzh.top/zh.html) |
| 截取整段内容或录屏 | Mac 滚动长截图、系统声音录屏 | scrolling screenshot on Mac, screen recording with system audio | 门户卡片和操作问答 · [滚动截图](https://apps.cduyzh.top/iScreenshot/zh/features/scrolling-capture/) · [屏幕录制](https://apps.cduyzh.top/iScreenshot/zh/features/screen-recorder/) |
| 在当前应用里翻译 | Mac 划词翻译、菜单栏翻译 | selected-text translation on Mac, menu bar translation | 门户卡片和操作问答 · [划词翻译](https://apps.cduyzh.top/iTrans/zh/features/selection-translation/) |
| 排查系统资源占用 | Mac 进程监控、CPU 和内存占用、端口占用 | Mac process monitor, CPU and memory usage, find which app is using a port | 门户 ProcessLens 卡片 · [项目说明](https://github.com/cduyzh/ProcessLens) |
| 腾出磁盘空间 | Mac 磁盘清理、查找大文件和重复文件 | Mac disk cleanup, find large and duplicate files | 门户 DiskSweep 卡片 · [项目说明](https://github.com/cduyzh/DiskSweep) |
| 整理菜单栏 | 隐藏 Mac 菜单栏图标 | hide Mac menu bar icons, menu bar organizer | 门户 MenuBarTidy 卡片 · [项目说明](https://github.com/cduyzh/MenuBarTidy) |
| 设置桌面壁纸 | Mac 视频壁纸、动态壁纸 | Mac video wallpaper, dynamic wallpapers | 门户 WallpaperLoop 卡片 · [项目说明](https://github.com/cduyzh/WallpaperLoop) |
| 转换视频片段 | 视频转实况照片、视频转 GIF | convert video to Live Photo or GIF | 门户 MediaSaver 卡片 · [项目说明](https://github.com/cduyzh/MediaSaver) |
| 用手势操作窗口 | Mac 触控板手势、窗口分屏、三指切换桌面 | Mac trackpad gestures, window tiling, switch desktops | 门户 TouchFlow 卡片 · [Apple 触控手势用语](https://support.apple.com/zh-cn/102482) |

维护应用资料时，更新 [`content/apps.json`](../content/apps.json) 中两种语言的标题、描述和链接，并根据公开产品页面核对支持的功能。用户常用的表达自然写入标题、页面简介、卡片或操作问答。产品页按语言链接，具体功能保留在相应产品站。参考 [Google 搜索要素](https://developers.google.com/search/docs/essentials)。

## 抓取与生成式搜索

- 爬虫直接读取预渲染的 HTML。英中首页分别声明自身 canonical，互相标注 `hreflang`，`x-default` 指向 `/`。门户 sitemap 只列两个首页，`robots.txt` 分别声明门户、iScreenshot 和 iTrans 的三个 sitemap。两个产品 sitemap 覆盖了原门户 sitemap 中的 24 个产品地址。参考 [多语言页面标注](https://developers.google.com/search/docs/specialty/international/localized-versions)与 [Google sitemap 指南](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)。
- JSON-LD 用 `CollectionPage`、`ItemList` 和 `SoftwareApplication` 表达目录和应用，应用名称、描述以及主要链接来自与页面相同的数据。正文中的操作问答给出实际步骤。`llms.txt` 和 `llms-full.txt` 分别提供简版索引和双语应用说明。生成式搜索的可发现性优先依赖可抓取正文、来源明确的内容和可跟随的链接。参考 [Google 生成式搜索优化指引](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)。

## 上线后核对

1. 在 Google Search Console 分别检查两个首页的抓取、索引与 Google 选定的 canonical，并核对三个 sitemap 的读取状态。使用“网页”和“查询”查看展示、点击和点击率，按语言页面分开对比发布前后同样长度的 28 天。参考 [Search Console 效果报告](https://support.google.com/webmasters/answer/7576553)和 [网址检查工具](https://support.google.com/webmasters/answer/9012289)。
2. 在支持该属性的搜索后台查看生成式搜索的引用和落地页。Bing Webmaster Tools 的 AI Performance 可用于核对引用页和触发主题。记录实际报告覆盖的日期及页面。参考 [Bing AI Performance](https://blogs.bing.com/search/2026/6/New-AI-Visibility-Insights-in-Bing-Webmaster-Tools-Intents-Topics-Citation-Share-Compare/)。
