# api

## 职责

统一 HTTP 客户端、类型、应用状态和格式化。

## 内容

仅放置与本目录职责一致的代码、资源或说明；密钥、运行数据和构建产物不入库。

## 依赖

仅依赖浏览器 fetch、Vue reactive 和本目录类型。不得导入页面或布局。所有路径经 BASE_URL 处理，不硬编码根路径，不将 API Key 保存到 localStorage。

## 入口

state.ts, types.ts, format.ts, client.ts, client.test.ts。

## 扩展

新增功能先明确契约与失败状态，再按现有目录边界实现，并补齐本目录说明和验收。

## 验证

在仓库根目录执行 `pnpm --dir web test && pnpm --dir web build`。
