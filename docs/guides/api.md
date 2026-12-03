# HTTP 与事件契约

所有路径均相对于部署前缀，例如 `/crewai/api/v1/runs`。API 内部前缀固定 `/api/v1`，浏览器客户端通过 Vite BASE_URL 计算外部路径。JSON 使用 snake_case。

| 能力 | 端点 |
|---|---|
| 认证 | GET auth/status；POST auth/setup、auth/login、auth/logout；PUT auth/password |
| 系统 | GET/PUT system/config；GET/PUT system/icon；GET system/worker |
| 模型 | GET/POST models；PUT models/{id}；POST models/{id}/test |
| 用途 | GET models/bindings/all；PUT models/bindings/{purpose} |
| 文件 | GET/POST files；GET files/{id}/download（图片支持 inline=true） |
| 工作流 | GET workflows |
| 运行 | GET/POST runs；GET runs/{id}；POST runs/{id}/retry |
| 事件 | GET runs/{id}/events |
| 用量 | GET usage（可按 run_id 过滤） |
| 状态与规范 | GET health；GET openapi.json（后者需要登录） |

成功响应直接返回数据，创建模型/文件为 201，创建或重试运行为 202。错误统一为 `{"error":{"code":"...","message":"..."}}`；参数错误可带字段路径，不回显输入。列表默认每页 50 条，使用非负 offset 加载后续记录。

除认证状态、首次初始化、登录退出、健康检查及公开项目外观之外，接口均要求会话。所有变更请求必须带 `X-Requested-With: crewai-base`。初始化还要求 BOOTSTRAP_TOKEN，重复初始化返回 409。密码更新撤销所有会话。

创建运行请求示例：

```json
{"workflow_id":"document_summary","title":"资料整理","text":"待整理文字","file_ids":[]}
```

默认最多 5 份不同文档，合并输入最多 60,000 字符。配置限制由后端执行。结果详情包含输入快照、脱敏模型快照、版本、状态、结构化结果、Markdown、时间与安全错误；不返回密钥和内部存储路径。

SSE 的 `progress` 事件带持久化递增 ID，以及 kind、message、created_at；`done` 表示已到终态，应关闭连接并读取详情。支持 Last-Event-ID 或 after 游标，每秒注释心跳；`auth_expired` 要求客户端关闭连接并重新登录。断开 SSE 不取消任务。

运行状态为 queued、running、succeeded、failed、interrupted。手动重试创建新 ID，retry_of 指向原记录，保留原输入、版本、模型参数及凭据引用。工作流版本已变化时拒绝重试，需创建新运行。

价格均为 USD/百万 Token，每次实际模型请求单独记录。pending 表示已开始调用而尚未取得最终回报；中断时不能推断 Token 或真实账单，未知值保持 null。
