# tests

## 职责

离线单元、API 和真实 Flow 桩测试。

## 内容

仅放置与本目录职责一致的代码、资源或说明；密钥、运行数据和构建产物不入库。

## 依赖

依赖 core、db 或明确声明的通用模块；禁止公共层导入 examples。

## 入口

conftest.py, stub_llm.py, test_auth.py, test_provider.py, test_files.py, test_runs.py。

## 扩展

新增功能先明确契约与失败状态，再按现有目录边界实现，并补齐本目录说明和验收。

## 验证

在仓库根目录执行 `uv run pytest`。
