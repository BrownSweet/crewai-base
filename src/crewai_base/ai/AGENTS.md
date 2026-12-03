# 局部开发约定

创建新流程先使用固定版本 CrewAI CLI 脚手架。结构化输出必须检查非空 Pydantic；每次运行新建 LLM、Agent、Task、Crew、Flow。同步 Flow 内使用同步 kickoff，不跨运行复用。进度和日志不写原文或密钥。
