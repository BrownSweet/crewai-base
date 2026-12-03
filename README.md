# CrewAI Base

一个可以复制后继续开发的 AI Web 应用底座：**Python 3.12 + FastAPI + CrewAI 1.15.30 + MySQL 8 + Vue 3 + TypeScript + Element Plus**。

## 职责

提供单管理员登录、项目设置、模型配置与用途绑定、文件解析、后台运行、实时进度、历史记录、模型用量以及 Docker 部署。附带可替换的「文本与文档整理」工作流，演示 Flow → Agent/Task → Pydantic → 结果归档。

## 内容

| 目录 | 用途 |
|---|---|
| [后端](src/crewai_base/README.md) | core、API、数据库、通用模块、AI 执行与示例 |
| [前端](web/README.md) | 布局、功能页面、统一 API 客户端 |
| [迁移](alembic/README.md) | 独立于来源项目的数据库基线 |
| [Docker](docker/README.md) | Nginx、API、Worker 与进程管理 |
| [开发指南](docs/guides/add-feature.md) | 如何增加业务模块和工作流 |
| [官方 Skills](.agents/skills/README.md) | 固定来源提交的 CrewAI 开发参考 |
| [验证记录](docs/reports/README.md) | 真实执行结果、边界和限制 |

每个自有目录都包含职责说明。项目不包含来源应用的业务模块、数据或凭据。

## 依赖

本地需要 Python 3.12、uv、Node >=20.19、pnpm 9.15.9 和专用 MySQL 8 数据库。生产只需要 Docker 和外部 MySQL，无需 Redis 或 CrewAI AMP 账户。

## 入口

首次安装依赖并配置 `.env` 后，可以一条命令启动 API、Worker 和前端：`uv run python scripts/start.py`。默认访问 `http://localhost:5178`，后端使用 8896，避免占用其他项目的 8000 端口；Ctrl+C 停止本次创建的进程，保留数据库。

```bash
uv sync --frozen
uv run python scripts/init_env.py
# 在本机编辑 .env 中的 MySQL 参数，不要将密钥发送到聊天
uv run crewai-base db-upgrade
uv run crewai-base api
```

另开终端启动 Worker：

```bash
uv run crewai-base worker
```

再开终端启动前端：

```bash
cd web
pnpm install --frozen-lockfile
pnpm dev
```

打开 `http://localhost:5173`，使用 `.env` 内 BOOTSTRAP_TOKEN 创建管理员。然后进入「设置」，保存模型、测试连接、绑定文档整理用途，再创建运行。保存模型不调用供应商，连接测试会产生一次模型调用。

模型接口须兼容 OpenAI Chat Completions，并支持 JSON 对象输出。没有凭据也能执行离线测试，但不能声称真实模型已经验证。

密码遗忘时运行 `uv run crewai-base reset-password`，终端隐藏输入，重置后全部会话失效。`uv run kickoff '待整理文字'` 可通过同一数据库与 Worker 执行示例。`uv run plot` 生成本地流程预览。

Docker 快速构建：

```bash
docker build --build-arg VITE_BASE_PATH=/ -t crewai-base:0.1.0 .
```

完整 `docker run`、子路径、HTTPS、迁移、升级及备份命令见 [部署指南](docs/guides/deployment.md)。镜像以非 root 用户运行，在容器端口 8080 提供整个 Web 应用。

## 扩展

先读 [AGENTS.md](AGENTS.md)、[上下文](CONTEXT.md) 与 [新增功能指南](docs/guides/add-feature.md)，在独立模块内实现业务。模板无硬编码行业逻辑，也不提供任意代码上传或可视化工作流编辑。

修改项目名称和图标可以直接通过网页设置。复制为新项目时保留锁文件、目录规范与迁移，使用新数据库、新数据卷以及新生成的环境密钥，不复制原项目 .env、数据、会话或 CrewAI 项目身份。

## 验证

```bash
uv run ruff check .
uv run pytest
uv run python scripts/check_docs.py
pnpm --dir web test
pnpm --dir web build
```

[验证指南](docs/guides/testing.md) 区分离线模型桩、MySQL、浏览器、Docker 和真实模型。源码完成、镜像构建与服务器部署分别报告。
