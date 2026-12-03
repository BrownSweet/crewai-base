from pydantic import BaseModel, Field
from sqlalchemy import select

from crewai_base.core.errors import AppError
from crewai_base.modules.files.models import FileRecord
from crewai_base.modules.models.models import ModelBinding, ModelProfile
from crewai_base.modules.models.service import snapshot
from crewai_base.modules.runs.models import Run, RunEvent

TERMINAL = {"succeeded", "failed", "interrupted"}


class RunInput(BaseModel):
    workflow_id: str = "document_summary"
    title: str = Field(default="文档整理", min_length=1, max_length=120)
    text: str = Field(default="", max_length=500000)
    file_ids: list[str] = Field(default_factory=list, max_length=20)


def add_event(db, run_id, kind, message):
    db.add(RunEvent(run_id=run_id, kind=kind, message=message))


def public_run(row, detail=True):
    data = {
        key: getattr(row, key)
        for key in (
            "id",
            "title",
            "workflow_id",
            "workflow_version",
            "status",
            "retry_of",
            "created_at",
            "started_at",
            "finished_at",
            "error",
            "model_snapshot",
        )
    }
    if detail:
        data.update(input_payload=row.input_payload, result=row.result, markdown=row.markdown)
    return data


def create_run(db, settings, registry, body):
    workflow = registry.require(body.workflow_id)
    if len(body.file_ids) > settings.max_files_per_run or len(body.file_ids) != len(set(body.file_ids)):
        raise AppError("invalid_files", f"最多选择 {settings.max_files_per_run} 个不同文件")
    files, parts = [], [body.text.strip()] if body.text.strip() else []
    for file_id in body.file_ids:
        row = db.get(FileRecord, file_id)
        if not row:
            raise AppError("not_found", "选中文件不存在", 404)
        if row.kind == "image":
            raise AppError("image_not_supported", "此工作流只整理文字；图片仅支持上传与预览")
        files.append({"id": row.id, "filename": row.filename, "text": row.extracted_text})
        parts.append(f"文件：{row.filename}\n{row.extracted_text}")
    source = "\n\n".join(parts)
    if not source.strip():
        raise AppError("empty_input", "请输入文字或选择文档")
    if len(source) > settings.max_input_chars:
        raise AppError("input_too_long", f"合并输入超过 {settings.max_input_chars} 字符，请拆分文档")
    binding = db.get(ModelBinding, workflow.purpose)
    profile = db.get(ModelProfile, binding.profile_id) if binding else None
    if not profile:
        raise AppError("model_not_configured", "请先在设置中配置模型并绑定工作流用途")
    row = Run(
        workflow_id=workflow.id,
        workflow_version=workflow.version,
        title=body.title,
        input_payload={"text": body.text, "files": files, "source_text": source},
        model_snapshot=snapshot(profile),
        secret_id=profile.secret_id,
    )
    db.add(row)
    db.flush()
    add_event(db, row.id, "queued", "等待 Worker 执行")
    db.commit()
    return public_run(row)


def retry_run(db, registry, row):
    if row.status not in TERMINAL:
        raise AppError("run_not_finished", "任务尚未结束，不能重试", 409)
    workflow = registry.require(row.workflow_id)
    if workflow.version != row.workflow_version:
        raise AppError("workflow_version_changed", "工作流版本已变化，请用当前版本重新创建任务", 409)
    retry = Run(
        workflow_id=row.workflow_id,
        workflow_version=row.workflow_version,
        title=row.title,
        input_payload=row.input_payload,
        model_snapshot=row.model_snapshot,
        secret_id=row.secret_id,
        retry_of=row.id,
    )
    db.add(retry)
    db.flush()
    add_event(db, retry.id, "queued", "手动重试：保留原运行输入和模型快照")
    db.commit()
    return public_run(retry)


def event_rows(db, run_id, after=0):
    return [
        {key: getattr(row, key) for key in ("id", "kind", "message", "created_at")}
        for row in db.scalars(
            select(RunEvent)
            .where(RunEvent.run_id == run_id, RunEvent.id > after)
            .order_by(RunEvent.id)
            .limit(100)
        )
    ]
