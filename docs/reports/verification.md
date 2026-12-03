# 验证记录：2026-10-24

## 已完成

- CrewAI 固定 1.15.30，Python 3.12；保留 uv.lock、pnpm-lock.yaml。项目从官方 Flow CLI 脚手架调整，官方开发 Skills 固定来源提交并保留许可证。
- 后端 `uv run pytest`：27 项通过。包括认证、会话撤销、CLI 隐藏输入重置、上传/解析/鉴权下载、真实 CrewAI Flow 配合官方离线桩、Pydantic 校验、重启中断、快照与凭据引用、SSE 续读、模型失败/超时、用量缺失、系统图标和鉴权 OpenAPI。
- 前端 `pnpm --dir web test`：6 项通过；TypeScript 检查与生产构建通过。验证了客户端前缀、Cookie、请求头、错误处理、Markdown 安全渲染和页面状态。
- `ruff check`、目录 README/本地链接/依赖方向/业务残留检查通过；`alembic check` 未发现结构差异。
- 根路径及 `/crewai/` 镜像完成真实 MySQL 8.4.10、真实 CrewAI 和本地模拟供应商的完整链路验证，具体证据见 [Docker 结果](docker-results.json)。模拟服务只返回合成结果，不访问真实模型。
- 镜像中的 46 个自有 Python 文件与当前工作区逐文件 SHA-256 一致，镜像身份见 [源码一致性记录](image-source-verification.json)。

## 容器与浏览器场景

镜像以 UID 10001 运行，Nginx/API/Worker 与数据库健康检查通过。覆盖首次管理员设置、Cookie 路径、文件与模型配置、实际后台 Flow、SSE Last-Event-ID、用量记录、SPA 深层路径和静态资源、匿名下载拒绝、容器删除重建后文件及运行结果保留。

在执行慢速合成模型调用时单独终止 API，Supervisor 重启后任务仍完成；终止 Worker 后原运行进入 interrupted，没有自动重放。运行记录与提交回执分别核对。

浏览器实际提交一条合成资料任务，页面从排队更新到完成，并显示摘要、要点和进度。Chrome 在 1440×1000 和 390×844 视口检查：工作台、窄屏导航与设置页面无横向溢出，控制台未见错误。深色主题可切换，验收后恢复浅色和默认视口。

![桌面工作台](dashboard-desktop.png)

![执行结果](run-desktop.png)

窄屏证据：[工作台](dashboard-mobile.png)、[模型设置](settings-mobile.png)。截图中的账号、模型和资料均为隔离验收环境内容。

## 本地交付状态

提供 `uv run python scripts/start.py`，默认前端 5178、后端 8896，同时启动独立 Worker。当前开发预览保持首次初始化状态，不沿用验收管理员或模型配置。环境文件由本地生成，密钥未写入源码和输出。

验收脚本默认清理自己创建的应用容器、数据卷和 smoke 数据库；专用测试 MySQL 保留供本地预览使用，与原有 MySQL 容器及来源项目隔离。

## 未验证与限制

- 未使用真实供应商凭据，因此没有真实模型的兼容性、质量、计费或限流验收结论。当前模型适配范围为支持 Chat Completions 与 JSON 对象输出的 OpenAI 兼容服务。
- 镜像在本机 Linux/arm64 Docker 环境验证；没有连接生产服务器、推送镜像或验证其他 CPU 架构。
- 前端构建有 Element Plus 主包较大的提示（主 JS gzip 约 342 KB）；构建成功，后续可按需导入优化。
- 第一版单管理员、单 Worker；无多租户、OCR、定时调度、可视化工作流编辑或任意代码执行功能。实时进度为阶段事件，不是逐 Token 输出。
