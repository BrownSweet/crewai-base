# web

## 职责

Vue 前端依赖、开发代理与构建配置。

## 内容

仅放置与本目录职责一致的代码、资源或说明；密钥、运行数据和构建产物不入库。

## 依赖

页面依赖 API 客户端和通用组件；通用组件不得依赖具体页面。

## 入口

pnpm-lock.yaml, index.html, package.json, tsconfig.json, vite.config.ts。

## 扩展

新增功能先明确契约与失败状态，再按现有目录边界实现，并补齐本目录说明和验收。

## 验证

在仓库根目录执行 `pnpm --dir web test && pnpm --dir web build`。
