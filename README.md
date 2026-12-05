# LifeQuest

**这是一个纯vibe-coding项目**

把读书、运动、早睡这些现实里的小目标，变成艾恩葛朗特的公会委托。每完成一次打卡，就能获得经验和柯尔、推进楼层攻略，再用攒下的柯尔兑换自己设定的现实奖励。

LifeQuest 是一个用中文界面的单人习惯养成 PWA，主题取材自《刀剑神域》。每套部署有自己的登录口令、角色和存档，想一起玩的朋友可以各自部署一套。手机浏览器支持添加到主屏幕。

[本机试用](#本机试用) · [手动部署到服务器](#手动部署到服务器) · [交给 AI 部署](#交给-ai-部署)

## 能玩什么

- **打卡与复盘** · 创建日常、周常、待办和戒断目标，查看日历、周报和月报。昨天忘了打卡，第二天还能补签。
- **攻略浮游城** · 打卡带动角色成长，挑战百层领主，解锁主线、异闻支线与二周目。
- **收集与奖励** · 开秘匣、收集和装备不同稀有度的战利品、解锁功勋，把游戏货币换成自己设定的现实奖励。

<p>
  <img src="docs/preview/img/03-home.webp" alt="主页与浮游城攻略进度" width="210">
  <img src="docs/preview/img/07-quests.webp" alt="委托列表与日常打卡" width="210">
  <img src="docs/preview/img/16-bag.webp" alt="行囊与装备收藏" width="210">
</p>

上图为早期版本界面。想看打卡、战斗和开匣演出，可以下载 [1 分钟玩法演示](docs/preview/video/promo-60s.mp4)。

前端用 Vue 3 + Vite，后端用 FastAPI + SQLite。Docker 会构建前端并把整套应用打进一个容器，主机只需 Git 和 Docker Compose。部署助手和应用是两回事，运行应用时可以把 `LQ_LLM_*` 全部留空。

## 本机试用

先启动 Docker Desktop（Windows / macOS）或 Docker Engine（Linux），确认 `docker compose version` 能正常运行。

```bash
git clone https://github.com/InfoLi/LifeQuest.git
cd LifeQuest
```

首次试用，把 `.env.example` 复制成 `.env`。macOS / Linux 用 `cp .env.example .env`，Windows PowerShell 用 `Copy-Item .env.example .env`。

用文本编辑器打开 `.env`，把 `LQ_PASSWORD=change-me` 换成自己设置的口令，推荐至少 12 位英文字母和数字。再把 `LQ_COOKIE_SECURE` 改成 `false`，让本机 HTTP 可以完成登录。默认端口是 `8090`，如有冲突可修改 `LQ_PORT`。

```bash
docker compose up -d --build --wait
docker compose ps
```

用浏览器打开 [http://127.0.0.1:8090](http://127.0.0.1:8090)，输入刚设置的口令、创建角色，就可以添加第一条委托。用 `docker compose stop` 暂停，用 `docker compose up -d` 继续，存档会保留。

## 手动部署到服务器

下面以 Debian / Ubuntu、Docker Compose 和 Nginx 为例。你需要 SSH 和 sudo 权限，以及一个指向服务器的域名或子域名。示例域名是 `quest.example.com`，替换成你自己的。

### 1. 取得源码并填写配置

确认服务器装有 Git 和 Docker Compose。可以直接克隆公开仓库，也可以从 GitHub 下载源码后传到服务器。

```bash
# 以下 Docker 命令假设当前用户可操作 Docker，需要时在命令前加 sudo。
docker compose version
git clone https://github.com/InfoLi/LifeQuest.git lifequest
cd lifequest
install -m 600 .env.example .env
nano .env
```

| 配置项 | 服务器上的填写方式 |
| --- | --- |
| `LQ_PASSWORD` | 更换示例口令。推荐使用至少 12 位英文字母和数字。 |
| `LQ_PORT` | 默认 `8090`。若端口已被占用，换一个空闲端口，并同步修改反向代理。 |
| `LQ_COOKIE_SECURE` | 使用 HTTPS 时保持 `true`。 |
| `LQ_LLM_*` | 可以留空。 |

以上复制命令用于首次部署。已有部署时继续使用自己的 `.env` 和数据卷。

### 2. 构建并启动

```bash
docker compose up -d --build --wait
docker compose ps
curl -fsS http://127.0.0.1:8090/api/health
```

健康检查应返回 `{"ok":true}`。修改过端口的话，检查时用实际端口。Compose 默认将应用端口绑定在服务器的 `127.0.0.1`，浏览器从外部访问时走下一步的反向代理。

### 3. 配置域名和 HTTPS

1. 在域名控制台把子域名的 **A 记录**指向服务器公网 IPv4。有可用的公网 IPv6 时，才配置对应的 AAAA 记录。在云安全组和服务器防火墙放行 TCP **80**、**443**。
2. 如果这台机器已有 Caddy、Traefik 或其他反向代理，就在现有代理里为该域名新增站点，转发到 LifeQuest 的本机端口，并通过该代理配置 HTTPS。以下命令适用于以 Nginx 做反向代理的 Debian / Ubuntu。已安装的包可从安装命令中省略。

```bash
sudo apt-get update
sudo apt-get install -y nginx certbot python3-certbot-nginx

# 首次添加站点，使用一个未被占用的站点名。
sudo cp deploy/nginx-lifequest.conf /etc/nginx/sites-available/lifequest
sudoedit /etc/nginx/sites-available/lifequest
```

在站点文件里，将 `server_name` 换成自己的域名，确认 `proxy_pass` 里的端口与 `LQ_PORT` 一致。保存后启用站点。若服务器的 Nginx 用 `conf.d` 管理站点，可把模板放到 `/etc/nginx/conf.d/lifequest.conf` 并跳过软链接这一步。

```bash
sudo ln -s /etc/nginx/sites-available/lifequest /etc/nginx/sites-enabled/lifequest
sudo nginx -t && sudo systemctl reload nginx

# 等 DNS 解析生效后申请证书。
sudo certbot --nginx -d quest.example.com --redirect
sudo certbot renew --dry-run

curl -fsS https://quest.example.com/api/health
curl -fsSI https://quest.example.com/
```

用手机打开自己的 HTTPS 地址，登录并创建角色。iPhone 在 Safari 的分享菜单选择「添加到主屏幕」。安卓在 Chrome 菜单选择「安装应用」或「添加到主屏幕」。

## 交给 AI 部署

把下面整段复制给能在目标服务器执行命令的 AI 助手，例如服务器上的 Hermes Agent 或有 SSH 访问权限的 Codex。先把方括号里的信息换成自己的。

```text
请帮我在自己的服务器部署 LifeQuest，并执行到可以用浏览器访问为止。

源码：https://github.com/InfoLi/LifeQuest
部署说明：仓库 README.md 的「手动部署到服务器」
服务器：[本机，或已授权的 SSH 别名]
域名：[例如 quest.example.com；只想在本机试用时填「仅本机」]
源码位置：[可访问的 GitHub 仓库、已拉取的目录，或我上传的源码压缩包路径]

先检查 Docker Compose、磁盘空间、站点域名以及 80、443 和 LifeQuest 端口的占用。
沿用现有反向代理和证书机制。部署过程中保留其他服务、站点和 Docker 数据卷。
如果这是现有 LifeQuest 实例，沿用 .env 和数据卷，更新前备份。
生成独立登录口令并写入权限为 600 的 .env，避免把口令写入日志或提交。
用 Docker Compose 构建并启动应用，宿主机端口绑定 127.0.0.1。
有域名时配置 HTTPS，保持 LQ_COOKIE_SECURE=true。
仅本机试用时跳过代理和证书，设置 LQ_COOKIE_SECURE=false。
LQ_LLM_* 可以留空。
验证容器状态、/api/health 和首页。有域名时也验证 HTTPS 和 HTTP 跳转。
需要我配置 DNS 或云安全组时，告诉我具体要做什么，再继续验证。
完成后告诉我访问地址、检查结果、如何安全获取登录口令，以及数据存放位置。
```

手上已有 `lifequest-*.tar.gz` 安装包时，可把包上传到自己的服务器，改用 [安装包部署指南](deploy/README-server.md)。包内自带已构建的前端和填好版本号的部署说明。

## 更新、备份与恢复

应用数据保存在 Compose 的 `lifequest-data` 数据卷。应用运行时每天创建一份 SQLite 快照，默认保留最近 14 份。角色设置里也可以导出 JSON 记录，恢复存档使用 SQLite 快照。

```bash
# 在仓库目录运行，先把自动快照备份到容器外。
mkdir -p lifequest-backups
docker compose cp lifequest:/data/backups/. ./lifequest-backups

# 拉取源码更新并重新构建，沿用原来的 .env 和数据卷。
git pull --ff-only
docker compose up -d --build --wait
docker compose ps
```

更新后再检查 `/api/health` 和首页。恢复会覆盖当前存档，先备份现有数据库，再按 [恢复步骤](deploy/README-server.md#8-日常运维) 操作。卸载容器但需要保留存档时使用 `docker compose down`，省略 `-v`。

常用排查命令是 `docker compose logs --tail 100 lifequest`。遇到 **502** 时检查容器是否正常，以及代理端口是否和 `LQ_PORT` 一致。登录后跳回登录页时，检查访问协议和 `LQ_COOKIE_SECURE` 是否匹配。

## 开发与打包

- 后端代码在 [`backend/app/`](backend/app/)。Docker 使用 Python 3.13。安装后端依赖及 `pytest`、`httpx` 后，可在 `backend/` 运行 `python -m pytest`。
- 前端代码在 [`frontend/`](frontend/)。Docker 使用 Node.js 24。在 `frontend/` 运行 `npm ci` 和 `npm run build` 可构建生产版。
- 在 Linux 或 WSL 中装好 Python、Node.js、npm 和 rsync 后，可从仓库根目录运行 `bash scripts/make-release.sh`，生成私下分发用的安装包、SHA-256 校验文件和服务器 AI 部署说明。
- 世界观、游戏规则与版本记录见 [设计文档](docs/DESIGN.md) 和 [开发记录](docs/PROGRESS.md)。

LifeQuest 是非商业的同人项目。《刀剑神域》相关设定与角色的权利归原权利人所有。
