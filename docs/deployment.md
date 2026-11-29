# 门户发布与回滚

`Portal checks` 在发往 `main` 的 PR 和 `main` 每次提交上运行。它生成双语静态 HTML，校验内容与 SEO 文件，运行发布回归测试，并打包同一份 `dist/`。`main` 检查通过后，GitHub Actions 将产物发布为 `portal-<commit>` 的 Release。腾讯云上的 systemd timer 每隔三分钟检查 `main`，核对 Release 标签、提交和资产 SHA-256，再切换门户版本。

发布版本只包含门户 HTML、样式、搜索索引文件和 `assets/`。产品子站继续使用原有目录和软链。每次切换校验中英文门户、样式、搜索文件和两个产品站的中英文入口，失败时恢复此前版本并暂停该提交的自动重试。线上 [release.json](https://apps.cduyzh.top/release.json) 只在检查通过后更新。

## 腾讯云首次安装

在可信工作树中通过 `npm run check` 和 `python3 deploy/test_deploy_portal.py` 后，将 `scripts/deploy-portal.py` 和 `deploy/` 上传至腾讯云的临时目录。以下从该目录用 Bash 执行。现有腾讯云部署的 SSH 别名是 `cduyzh-tencent`，Caddy 容器是 `cduyzh-caddy`。

```bash
set -euo pipefail

stage="$PWD"
stack=/opt/cduyzh/server-stack
candidate="$(mktemp)"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
backup="$stack/Caddyfile.pre-portal-$stamp"

install -m 0755 "$stage/scripts/deploy-portal.py" /opt/cduyzh/deploy/deploy-portal.py
/opt/cduyzh/deploy/deploy-portal.py bootstrap

python3 - "$stack/Caddyfile" "$stage/deploy/Caddyfile.portal" > "$candidate" <<'PY'
from pathlib import Path
import re
import sys

existing, portal = (Path(path).read_text() for path in sys.argv[1:])
updated, count = re.subn(
    r"(?ms)^apps\.cduyzh\.top[ \t]*\{\n.*?^\}[ \t]*$",
    lambda _: portal.rstrip(),
    existing,
)
if count != 1:
    raise SystemExit("Expected exactly one apps.cduyzh.top Caddy site block")
print(updated, end="")
PY

docker exec -i cduyzh-caddy caddy adapt --config - --adapter caddyfile --validate < "$candidate" > /dev/null
cp -p "$stack/Caddyfile" "$backup"
cat "$candidate" > "$stack/Caddyfile"

# The production Caddy admin API is disabled. Restart the Compose service so
# the file-mounted Caddyfile is loaded by the container.
if ! (cd "$stack" && docker compose restart caddy); then
    cat "$backup" > "$stack/Caddyfile"
    (cd "$stack" && docker compose restart caddy)
    exit 1
fi
if ! (cd "$stack" && docker compose ps --status running --services | grep -qx caddy); then
    cat "$backup" > "$stack/Caddyfile"
    (cd "$stack" && docker compose restart caddy)
    exit 1
fi
rm -f "$candidate"
```

第一次切换路由后，`/release.json` 应返回 `{"commit":"legacy"}`。核对 `/` 和 `/zh.html` 仍是迁移前的页面，`/en.html` 和 `/index.html` 返回 308，`/iTrans/`、`/iScreenshot/` 及其 `zh.html` 正常。现有 Caddyfile 是文件级挂载，修改内容时保留文件的 inode，因此上面在验证配置后原位写入，再通过 Compose 重启加载。

```bash
sudo install -m 0644 deploy/cduyzh-apps-portal.service deploy/cduyzh-apps-portal.timer /etc/systemd/system/
sudo systemd-analyze verify /etc/systemd/system/cduyzh-apps-portal.service /etc/systemd/system/cduyzh-apps-portal.timer
sudo systemctl daemon-reload
sudo systemctl enable --now cduyzh-apps-portal.timer
sudo systemctl start cduyzh-apps-portal.service
```

旧的 `/opt/cduyzh/deploy/update-apps-portal.sh` 直接复制 `main` 的源码，已经退出门户发布流程。新版本由 timer 拉取 GitHub Release，无需在服务器保存 GitHub Token，也无需打开新的入口或给 GitHub 配置 SSH 密钥。

## 日常发布和恢复

```bash
# 查看线上提交和服务器状态
curl -fsS https://apps.cduyzh.top/release.json
/opt/cduyzh/deploy/deploy-portal.py status
sudo journalctl -u cduyzh-apps-portal.service -n 50 --no-pager

# 回滚到上一版，或附带已部署的完整 SHA
/opt/cduyzh/deploy/deploy-portal.py rollback

# 重试被暂停的 main 提交
/opt/cduyzh/deploy/deploy-portal.py pull --retry
```

回滚后，定时任务会等待新的 `main` 提交，或等待手动重试。已拉取的版本保存在 `/opt/cduyzh/apps/mac-apps/.portal/releases/`，可通过 `rollback <commit>` 恢复。需要撤销首次安装时，先停止 timer，再用记录的备份恢复原 Caddyfile 内容并 reload。原门户文件和产品目录仍在原位。
