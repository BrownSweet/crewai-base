# document_summary

## 职责

文档整理 Flow、Agent/Task 和 Pydantic 结果。

## 内容

仅放置与本目录职责一致的代码、资源或说明；密钥、运行数据和构建产物不入库。

## 依赖

依赖 CrewAI、Pydantic、ai.registry 和 core.errors。模型与进度函数由 Worker 注入；本目录不读取凭据、不自行连接数据库、不获取业务执行权限。

## 入口

__init__.py, flow.py。

## 扩展

新增功能先明确契约与失败状态，再按现有目录边界实现，并补齐本目录说明和验收。

## 验证

在仓库根目录执行 `uv run pytest`。
