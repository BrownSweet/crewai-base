# reports

## 职责

有证据的验证记录与限制。

## 内容

仅放置与本目录职责一致的代码、资源或说明；密钥、运行数据和构建产物不入库。

## 依赖

按根 AGENTS.md 与 CONTEXT.md 维护，不引入运行时业务依赖。

## 入口

- [验证记录](verification.md)：测试、容器、浏览器与未验证边界。
- [Docker 结果](docker-results.json)：两种路径的完整链路场景。
- [镜像源码一致性](image-source-verification.json)：镜像 ID 与逐文件核对结果。
- 本目录 PNG：隔离测试环境的桌面、窄屏与运行结果截图。

## 扩展

新增功能先明确契约与失败状态，再按现有目录边界实现，并补齐本目录说明和验收。

## 验证

在仓库根目录执行 `uv run python scripts/check_docs.py`。
