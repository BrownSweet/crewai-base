# 验证指南

## 离线基础检查

```bash
uv sync --frozen
uv run ruff check .
uv run pytest
uv run python scripts/check_docs.py
cd web
pnpm install --frozen-lockfile
pnpm test
pnpm build
```

默认 pytest 使用 SQLite 临时库测试通用行为，不能替代 MySQL 验收。真实 CrewAI Flow 与官方 BaseLLM 桩配合，验证提示词传递、Agent/Task、结构化结果和状态。外部网络连接在测试中被拒绝，模型接口另外通过模拟响应覆盖超时、失败与用量。

MySQL 和 Docker 验收使用以下命令（首次创建 MySQL 后等待其初始化完成，再运行验收）：

```bash
uv run python scripts/create_test_db.py
docker build -t crewai-base:local .
docker build --build-arg VITE_BASE_PATH=/crewai/ -t crewai-base:prefix .
uv run python scripts/smoke_docker.py
```

已有本项目测试 MySQL 时跳过创建步骤。脚本使用专用端口 33071、私有 `.env.smoke-db`，拒绝覆盖已有配置。验收仅创建自己的测试数据库、容器和卷，默认结束时清理它们；MySQL 容器保留供后续验证。应用测试密钥独立生成，不读取开发或生产 `.env`。使用合成资料与本地 OpenAI 兼容模拟服务，不调用真实模型。可加 `--keep` 保留环境用于浏览器检查；结束后显式清理测试容器、卷和数据库。

浏览器验收包括登录、初始化、模型配置、创建任务、SSE 结果、文件管理、用量、密码修改和系统外观；同时检查 1440 px 与 390 px 下的导航、布局、横向溢出及浏览器错误。

## 真实模型验证

真实供应商验证需要明确授权及该供应商凭据。先在网页保存兼容 API 模型，再点击「测试连接」（一次付费请求），绑定用途后运行一条合成文档整理任务。检查结果、校验、Token 与估算费用。离线桩通过不代表真实模型质量或供应商兼容性已经通过。

## 交付记录

记录具体命令、结果、跳过原因和边界。源码、单元测试、MySQL、浏览器、镜像、容器、真实模型及生产服务器部署是独立结论。
