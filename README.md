# cduyzh Mac Apps

[简体中文](README.zh-CN.md) · [English site](https://apps.cduyzh.top/) · [中文站点](https://apps.cduyzh.top/zh.html)

Native macOS utilities by [cduyzh](https://www.cduyzh.top/).

| App | What it does | Links |
| --- | --- | --- |
| iScreenshot | Scrolling screenshots, annotation, and screen recording with system audio | [Product page](https://apps.cduyzh.top/iScreenshot/) · [GitHub (SnapScreen)](https://github.com/cduyzh/SnapScreen) |
| iTrans | Translate selected text with Google, DeepSeek, or the local Magpie gateway/Codex CLI | [Product page](https://apps.cduyzh.top/iTrans/) · [GitHub](https://github.com/cduyzh/iTrans) |
| ProcessLens | CPU, memory, network, and port monitoring | [GitHub](https://github.com/cduyzh/ProcessLens) |
| DiskSweep | Find large and duplicate files and move them to the Trash | [GitHub](https://github.com/cduyzh/DiskSweep) |
| MenuBarTidy | Hide and reveal menu bar icons | [GitHub](https://github.com/cduyzh/MenuBarTidy) |
| WallpaperLoop | Schedule video and photo wallpapers for different displays | [GitHub](https://github.com/cduyzh/WallpaperLoop) |
| MediaSaver | Save video clips and make Live Photos or GIFs | [GitHub](https://github.com/cduyzh/MediaSaver) |
| TouchFlow | Tile windows and switch desktops with trackpad gestures | Public project page pending |

## Edit and preview

Use Node.js 24. The site has zero npm dependencies.

```sh
npm run check
npm run preview
```

The preview serves `dist/` and prints its local URL. `npm run build` generates the same static files without running the checks. Edit the bilingual text and app links in [`content/apps.json`](content/apps.json). The shared HTML template is in [`src/render.mjs`](src/render.mjs), and colors, type, and layout are in [`styles.css`](styles.css).

## Publish

GitHub Actions checks pull requests and packages the pre-rendered portal from `main` into a release tagged `portal-<commit>`. Tencent Cloud checks for that release, verifies its archive, switches the active portal, and runs production checks. The product sites maintain their own releases. See the [deployment runbook](docs/deployment.md) for status and rollback commands.

English is served at `/` and Simplified Chinese at `/zh.html`. The legacy `/en.html` address redirects to `/`. The build writes HTML, language alternates, JSON-LD, the portal sitemap, and discovery text. The generated `robots.txt` also references the two product sitemaps. See the [SEO and GEO notes](docs/seo-geo.md) for the keyword map and search monitoring.
