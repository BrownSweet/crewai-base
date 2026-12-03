# scripts

## 职责

开发与验收辅助脚本。

## 内容

仅放置与本目录职责一致的代码、资源或说明；密钥、运行数据和构建产物不入库。

## 依赖

按根 AGENTS.md 与 CONTEXT.md 维护，不引入运行时业务依赖。

## 入口

- `init_env.py`：创建全新环境密钥，拒绝覆盖已有文件，不输出密钥。
- `start.py`：统一启动本地 API、Worker、Vite；退出只停止本次创建的进程。
- `check_docs.py`：检查目录说明、文档链接、公共层依赖方向和业务残留。
- `smoke_docker.py`：独立 MySQL 数据库与 Docker 的完整链路验收；使用合成资料。
- `mock_provider.py`：仅用于验收的本地 OpenAI 兼容模拟服务，不调用真实供应商。
- `create_test_db.py`：首次创建专用测试 MySQL 和私有凭据，拒绝覆盖已有资源。

## 扩展

新增功能先明确契约与失败状态，再按现有目录边界实现，并补齐本目录说明和验收。

## 验证

在仓库根目录执行 `uv run python scripts/check_docs.py`。
