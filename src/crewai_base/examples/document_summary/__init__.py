from crewai_base.ai.registry import Workflow


def execute(source_text, llm, progress):
    from crewai_base.examples.document_summary.flow import execute as run

    return run(source_text, llm, progress)


WORKFLOW = Workflow(
    id="document_summary",
    version="1.0.0",
    name="文本与文档整理",
    description="输入文字或文档，生成摘要、要点和结构化结果。图片仅支持预览。",
    purpose="document_summary",
    execute=execute,
)
