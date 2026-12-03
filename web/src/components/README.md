# components

## 职责

安全 Markdown、页面状态等通用组件。

## 内容

仅放置与本目录职责一致的代码、资源或说明；密钥、运行数据和构建产物不入库。

## 依赖

依赖 Vue、Element Plus、MarkdownIt 和 DOMPurify，不导入具体功能页面。Markdown 禁用原生 HTML 后仍必须消毒；不可增加不可信 v-html 快捷入口。

## 入口

MarkdownContent.vue, MarkdownContent.test.ts, PageState.vue, NotFound.vue。

## 扩展

新增功能先明确契约与失败状态，再按现有目录边界实现，并补齐本目录说明和验收。

## 验证

在仓库根目录执行 `pnpm --dir web test && pnpm --dir web build`。
