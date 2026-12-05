# LifeQuest {{VERSION}} 部署说明（写给服务器上的 AI 助手）

你好。这份说明交给这台服务器上的 AI 助手（例如 Hermes Agent）执行。
下文的"主人"指这台服务器的主人，也是 LifeQuest 的唯一用户。主人不是程序员：向主人汇报时请用简单中文；需要主人亲手做的事（域名解析、云控制台防火墙）请一步步写清楚。

## 0. 要做成什么样

- **LifeQuest** 是主人自用的习惯养成网页应用（PWA）：单用户、密码登录，后端是 Python（FastAPI + SQLite），前端已经构建好，在包里的 `static/` 目录。
- **目标**：用 Docker 在本机运行它，只监听 `127.0.0.1`；Nginx 反向代理主人的子域名，并配好 Let's Encrypt HTTPS。主人用手机浏览器打开 `https://子域名`，添加到主屏幕后像 App 一样使用。
- **安装包**：`lifequest-{{VERSION}}.tar.gz`（主人会告诉你它在服务器上的位置）。旁边如果有 `lifequest-{{VERSION}}.tar.gz.sha256`，先校验。

包内文件：

| 文件 | 作用 |
|---|---|
| `Dockerfile` | 运行镜像（python:3.13-slim，依赖版本已固定）|
| `docker-compose.yml` | 容器配置：只绑定 127.0.0.1、内存上限 256 MB、CPU 上限 1 核、日志轮转 |
| `.env.example` | 配置模板，复制成 `.env` 再填 |
| `deploy/nginx-lifequest.conf` | Nginx 站点模板 |
| `app/`、`static/`、`requirements.txt` | 程序本体，不需要改 |

## 1. 必须遵守的规则

1. 这台服务器上已经运行着 Hermes Agent（很可能就是正在读这份说明的你）和主人的其他服务。**不要停止、重启或修改它们，也不要占用它们的端口。**
2. **不要删除或覆盖**已有的 Nginx 站点、证书、防火墙规则、Docker 容器、镜像和数据卷。遇到冲突先停下，向主人说明情况和可选方案，等主人决定。
3. LifeQuest 的端口只绑定 `127.0.0.1`，不直接对公网开放（`docker-compose.yml` 已经这样写，不要改）。
4. 登录密码只发给主人本人，不要写进日志、群聊或任何公开位置。`.env` 的权限设为 `600`。
5. 安装包是私人的，**不要上传**到 GitHub、网盘或任何公开位置。
6. 不要修改服务器的系统时区。应用按主人在 App 里的设置（默认 `Asia/Singapore`）计算"今天"，与服务器在哪无关。
7. 每完成一个阶段（第 3–7 节），向主人简短汇报一次进度。

## 2. 先向主人确认三件事

1. **子域名**，例如 `quest.主人的域名.com`。
   主人需要在域名服务商处添加一条 **A 记录**：主机名填子域名前缀（例如 `quest`），值填本服务器的公网 IPv4。你可以先查出 IP 告诉主人：`curl -4 -s https://ifconfig.me`。
   除非确认服务器有可用的公网 IPv6，否则**不要**添加 AAAA 记录。
2. **登录密码**：可以由主人自己定，也可以由你生成后告诉主人。要求至少 12 位，只用字母和数字。生成命令：
   `tr -dc 'A-Za-z0-9' </dev/urandom | head -c 16; echo`
3. **邮箱**（可选）：用于接收 Let's Encrypt 证书到期提醒。没有也可以。

## 3. 检查环境（只读，不做任何修改）

```bash
cat /etc/os-release; uname -m
free -h; df -h /
sudo ss -ltnp                      # 列出已占用的端口和对应程序
systemctl is-active nginx apache2 caddy 2>/dev/null
docker --version; docker compose version
sudo ufw status 2>/dev/null
```

按结果判断：

- **内存**：LifeQuest 平时约 100 MB（上限 256 MB），Docker 本身约 100 MB。如果 `available` 少于 500 MB，先告诉主人。
- **磁盘**：剩余空间至少 2 GB（镜像约 200 MB，构建时临时占用更多）。
- **80 / 443 端口**：
  - 空闲，或已被 **Nginx** 占用：照常进行，后面在 Nginx 里新增一个站点即可。
  - 被 **Caddy / Apache / 其他程序**（包括 Hermes 自带的网页服务）占用：**停下来问主人**。通常的做法是在已有的网页服务器里加一个反向代理站点，例如 Caddy 只需加两行：`子域名 { reverse_proxy 127.0.0.1:端口 }`。不要为了装 Nginx 而停掉已有的服务。
- **LifeQuest 端口**：默认 `8090`。如果已被占用，在 `8090–8099` 里选一个空闲的，记作 `端口`。

## 4. 安装 Docker（已安装、并且 `docker compose version` 能正常输出版本号，就跳过本节）

Debian / Ubuntu 使用 Docker 官方脚本：

```bash
curl -fsSL https://get.docker.com -o /tmp/get-docker.sh
sudo sh /tmp/get-docker.sh
sudo systemctl enable --now docker
docker compose version             # 能输出版本号即可
```

其他发行版请按 https://docs.docker.com/engine/install/ 安装。

## 5. 部署应用

```bash
# 校验安装包（有 .sha256 文件时执行；输出 OK 才继续）
cd 安装包所在目录 && sha256sum -c lifequest-{{VERSION}}.tar.gz.sha256

sudo mkdir -p /opt/lifequest
sudo tar -xzf lifequest-{{VERSION}}.tar.gz -C /opt/lifequest --strip-components=1
cd /opt/lifequest
sudo cp .env.example .env
sudo chmod 600 .env
```

编辑 `/opt/lifequest/.env`，只改这两项，其余保持默认：

- `LQ_PASSWORD=第 2 节确定的密码`（不要加引号）
- `LQ_PORT=第 3 节选定的端口`

`LQ_COOKIE_SECURE` 保持 `true`；`LQ_LLM_*` 三项保持留空（主人暂时不接 AI）。

```bash
sudo docker compose up -d --build                  # 首次构建约 1–3 分钟
sudo docker compose ps                             # 等 STATUS 显示 (healthy)，约 15 秒
curl -s http://127.0.0.1:端口/api/health            # 应输出 {"ok":true}
curl -s http://127.0.0.1:端口/ | head -c 200        # 应是一段以 <!DOCTYPE html> 开头的 HTML
```

如果不正常，查看日志：`sudo docker compose logs --tail 100`。

## 6. Nginx 与 HTTPS

如果还没有安装 Nginx（并且第 3 节确认 80/443 空闲）：

```bash
sudo apt-get update && sudo apt-get install -y nginx certbot python3-certbot-nginx
```

添加站点（如果系统没有 `sites-available` 目录，就把文件放到 `/etc/nginx/conf.d/lifequest.conf`，并跳过 `ln` 那一步）：

```bash
sudo cp /opt/lifequest/deploy/nginx-lifequest.conf /etc/nginx/sites-available/lifequest
sudo sed -i 's/quest\.example\.com/子域名/; s/127\.0\.0\.1:8090/127.0.0.1:端口/' /etc/nginx/sites-available/lifequest
sudo ln -s /etc/nginx/sites-available/lifequest /etc/nginx/sites-enabled/lifequest
sudo nginx -t && sudo systemctl reload nginx
```

申请证书前先确认三件事：

- **域名解析已生效**：`getent hosts 子域名` 显示的 IP 应等于本机公网 IP。如果不等，请主人检查 A 记录，或等几分钟再试。
- **系统防火墙**：如果 `ufw` 处于开启状态，放行网页端口：`sudo ufw allow 80/tcp && sudo ufw allow 443/tcp`（只添加规则；如果 ufw 是关闭的，不要开启它）。
- **云服务商的安全组 / 防火墙**：需要放行 TCP 80 和 443。这一步你做不了，请主人在云服务商控制台里操作。

申请证书：

```bash
# 有邮箱：
sudo certbot --nginx -d 子域名 --redirect --agree-tos --no-eff-email -m 主人邮箱
# 没有邮箱：
sudo certbot --nginx -d 子域名 --redirect --agree-tos --register-unsafely-without-email

sudo certbot renew --dry-run       # 确认证书能自动续期
```

## 7. 最终检查，然后告诉主人

```bash
curl -s https://子域名/api/health                   # {"ok":true}
curl -sI http://子域名/ | head -3                   # 应是 301，跳转到 https
curl -sI https://子域名/ | grep -i x-robots-tag     # noindex, nofollow
free -h                                             # 确认内存仍然充足，Hermes 运行正常
```

然后把下面这段话发给主人（替换其中的子域名和密码）：

> LifeQuest 已经部署好了：https://子域名
> 登录密码：xxxxx（登录一次可以保持 90 天）
> - **iPhone**：用 Safari 打开 → 点底部"分享"按钮 → "添加到主屏幕"。
> - **安卓**：用 Chrome 打开 → 右上角 ⋮ → "添加到主屏幕"或"安装应用"。
> - 第一次打开时创建角色。"今天"默认按新加坡时间计算，可以在"角色 → 设置"里修改时区。
> - iPhone 开着静音开关时，音效也会被静音。
> - 数据每天自动备份一次，保留最近 14 天。

## 8. 日常运维

```bash
cd /opt/lifequest
sudo docker compose ps                    # 状态
sudo docker compose logs --tail 100       # 日志
sudo docker compose restart               # 重启
```

**数据**存放在 Docker 数据卷 `lifequest_lifequest-data` 里。重建或更新容器都不会丢数据。

**自动备份**：应用每天在数据卷的 `/data/backups/` 里做一次快照，保留 14 天。建议再把快照每天复制一份到宿主机目录（征得主人同意后设置）：

```bash
sudo mkdir -p /var/backups/lifequest
echo '15 4 * * * root docker cp lifequest:/data/backups/. /var/backups/lifequest/ >/dev/null 2>&1; find /var/backups/lifequest -name "lifequest-*.db" -mtime +90 -delete' | sudo tee /etc/cron.d/lifequest-backup
```

**恢复**某一天的备份（会覆盖当前数据，必须先征得主人同意）：

```bash
cd /opt/lifequest
sudo docker compose stop
sudo docker run --rm -v lifequest_lifequest-data:/data -v /var/backups/lifequest:/in alpine \
  sh -c "cp /in/lifequest-YYYYMMDD.db /data/lifequest.db && rm -f /data/lifequest.db-wal /data/lifequest.db-shm && chown 1000:1000 /data/lifequest.db"
sudo docker compose start
```

## 9. 更新到新版本（主人给你新的安装包时）

```bash
cd /opt/lifequest
# 1) 更新前先做一份快照
sudo docker compose exec -T lifequest python -c "import sqlite3,time; s=sqlite3.connect('/data/lifequest.db'); d=sqlite3.connect('/data/backups/pre-update-'+time.strftime('%Y%m%d%H%M')+'.db'); s.backup(d); d.close()"
# 2) 换程序文件（.env 和数据都不在包里，不会被动到）
sudo rm -rf /opt/lifequest/app /opt/lifequest/static
sudo tar -xzf 新安装包.tar.gz -C /opt/lifequest --strip-components=1
# 3) 重建并启动，然后按第 5 节和第 7 节的方法检查
sudo docker compose up -d --build
sudo docker image prune -f --filter label=app=lifequest     # 只清理 LifeQuest 的旧镜像
```

如果新包里的 `.env.example` 新增了配置项，对照着把新增的项补进 `.env`。

新版本第一次启动时会自动升级数据库结构（例如 1.0.3 给打卡记录加了一列），不需要手动操作。万一启动失败，用第 1 步的快照回退，并把 `docker compose logs --tail 100` 的输出发给主人。

## 10. 常见问题

| 现象 | 原因与处理 |
|---|---|
| certbot 报 DNS / 验证失败 | A 记录还没生效或填错了；云安全组没有放行 80；存在指向别处的 AAAA 记录。|
| 浏览器显示 502 Bad Gateway | 容器没有在运行（`docker compose ps`），或者 Nginx 配置里的端口和 `.env` 里的 `LQ_PORT` 不一致。|
| 登录后又回到登录页 | 必须通过 `https://` 访问（登录 Cookie 只在 HTTPS 下有效）。|
| `nginx -t` 报 address family not supported | 服务器没有 IPv6：删掉站点文件里的 `listen [::]:80;` 那一行。|
| 容器反复重启 | 看日志。如果提示 `LQ_PASSWORD is not set`，就是 `.env` 里没有填密码。|
| 担心影响 Hermes | LifeQuest 被限制在 256 MB 内存、1 核 CPU 以内。用 `docker stats --no-stream lifequest` 查看它的实际占用。|

## 11. 卸载（只在主人明确要求时）

```bash
cd /opt/lifequest && sudo docker compose down          # 停止并删除容器，数据卷保留
# 彻底删除数据（不可恢复，必须先确认主人已备份）：
# sudo docker volume rm lifequest_lifequest-data
```
