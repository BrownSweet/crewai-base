# core

## 职责

配置、安全、日志与错误等技术基础。

## 内容

仅放置与本目录职责一致的代码、资源或说明；密钥、运行数据和构建产物不入库。

## 依赖

只依赖 Python 标准库、Pydantic、密码/加密库及 SQLAlchemy URL 工具，不依赖 api、modules、ai 或 examples。不要将业务表、路由和提示词放入这里。

## 入口

logging.py, config.py, security.py, __init__.py, errors.py。

## 扩展

新增功能先明确契约与失败状态，再按现有目录边界实现，并补齐本目录说明和验收。

## 验证

在仓库根目录执行 `uv run pytest`。
