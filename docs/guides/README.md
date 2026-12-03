# guides

## 职责

开发、测试和部署指南。

## 内容

仅放置与本目录职责一致的代码、资源或说明；密钥、运行数据和构建产物不入库。

## 依赖

按根 AGENTS.md 与 CONTEXT.md 维护，不引入运行时业务依赖。

## 入口

add-feature.md, testing.md, deployment.md。

## 扩展

新增功能先明确契约与失败状态，再按现有目录边界实现，并补齐本目录说明和验收。

## 验证

在仓库根目录执行 `uv run python scripts/check_docs.py`。
