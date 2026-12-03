# Docker 部署、更新与恢复

## 准备

要求外部 MySQL 8、专用数据库及最小范围应用账号，数据库字符集 utf8mb4。主机安装 Docker。

在项目根目录执行 `uv sync --frozen` 和 `uv run python scripts/init_env.py`，它以 600 权限创建 `.env`，不输出密钥。编辑 MySQL 参数。若已有 `.env`，脚本拒绝覆盖。

`APP_SECRET_KEY` 加密模型凭据，必须稳定保留。`BOOTSTRAP_TOKEN` 仅用于首次网页创建管理员，打开本机 `.env` 查看后在初始化页面填写，不发送到聊天或日志。

## 构建与启动

镜像应按服务器 CPU 架构构建。本机 Apple Silicon 验收使用 linux/arm64；若目标服务器是 x86_64，可在该服务器原生构建，或使用 `docker buildx build --platform linux/amd64 --load -t crewai-base:0.1.0 .` 构建后另行验收。本次未验证跨架构镜像。

```bash
docker build --build-arg VITE_BASE_PATH=/ -t crewai-base:0.1.0 .
docker run -d --name crewai-base --restart unless-stopped \
  --env-file .env \
  -e MYSQL_IP=host.docker.internal -e MYSQL_PORT=3306 \
  -e DATA_DIR=/app/data -e UPLOAD_DIR=/app/uploads \
  --add-host=host.docker.internal:host-gateway \
  -p 127.0.0.1:8088:8080 \
  -v crewai-base-data:/app/data -v crewai-base-uploads:/app/uploads \
  crewai-base:0.1.0
```

远端 MySQL 改为实际地址并去掉 host-gateway 选项；容器内 127.0.0.1 是容器自身。`.env` 中 TRUSTED_HOSTS 必须包含用户访问的域名或 IP，以逗号分隔，不包括端口。

本机访问 `http://127.0.0.1:8088`。对外访问交给外层 HTTPS 反向代理，参考 [Nginx 示例](../../docker/host-nginx.conf.example)，设置 `COOKIE_SECURE=true`。纯 HTTP 验收保持 false，否则浏览器不会发送 Cookie。

应用镜像内监听 8080，API 仅监听容器本地 8000。以 UID/GID 10001 运行，命名卷自动初始化目录权限；若改用宿主机绑定目录，先授予该 UID/GID 读写权限。

子路径部署需重新构建：`docker build --build-arg VITE_BASE_PATH=/crewai/ -t crewai-base:0.1.0-prefix .`。外层反代保留 `/crewai/`，例如 `/crewai/api/v1/runs`；不要剥离后再转发。Cookie 路径由内层 Nginx 重写。

## 状态和迁移

```bash
docker logs --tail 100 crewai-base
docker inspect --format '{{.State.Health.Status}}' crewai-base
docker exec crewai-base crewai-base healthcheck
docker exec -it crewai-base crewai-base reset-password
```

Docker 健康检查同时检查 API、数据库和 Worker 心跳；网页工作台也显示 Worker 状态。`/healthz` 只检查 API 与数据库。

启动默认先执行迁移，失败则容器停止，不会带着旧结构继续启动。设置 `AUTO_MIGRATE=0` 时，发布前手动执行 `docker run --rm --env-file .env IMAGE crewai-base db-upgrade`，同样须覆盖容器数据库地址等参数。

同一数据库只运行一个应用 Worker；第一版不支持多副本扩容。总运行时限为模型请求超时加 60 秒启动余量。排队没有过期时间；停止或重启 Worker 后遗留运行被中断，管理员决定是否重试。

## 更新和备份

更新前停止旧应用并备份 MySQL、上传卷、数据卷和 `.env`。部署新镜像时复用同样的数据库、卷和加密密钥。禁止同时启动新旧 Worker。镜像回滚须先确认迁移向后兼容；涉及结构改变时按对应迁移方案恢复数据库备份。

MySQL 备份包含用户、会话、模型配置、加密凭据、文件元数据、输入快照、运行、事件和用量；uploads 卷保存原文件。还原时须匹配同一份元数据与原文件，并恢复原 APP_SECRET_KEY，否则旧凭据无法解密。

数据库账号密码、模型密钥、初始化凭证、会话令牌和完整上传文档不得写入构建上下文或发布记录。镜像不包含 `.env`、开发 Skills、测试或来源项目数据。
