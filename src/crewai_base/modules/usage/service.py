from crewai_base.modules.usage.models import Usage


def record_usage(sessions, snapshot, purpose, run_id, elapsed_ms, status, usage=None, usage_id=None):
    input_tokens = getattr(usage, "prompt_tokens", None)
    output_tokens = getattr(usage, "completion_tokens", None)
    cost = None
    if all(
        value is not None
        for value in (input_tokens, output_tokens, snapshot.get("input_price"), snapshot.get("output_price"))
    ):
        cost = (input_tokens * snapshot["input_price"] + output_tokens * snapshot["output_price"]) / 1_000_000
    with sessions.begin() as db:
        row = (
            db.get(Usage, usage_id)
            if usage_id
            else Usage(run_id=run_id, profile_id=snapshot["id"], model=snapshot["model"], purpose=purpose)
        )
        row.duration_ms, row.status = elapsed_ms, status
        row.input_tokens, row.output_tokens, row.estimated_cost = input_tokens, output_tokens, cost
        db.add(row)
        db.flush()
        return row.id


def public_usage(row):
    return {
        key: getattr(row, key)
        for key in (
            "id",
            "run_id",
            "model",
            "purpose",
            "status",
            "input_tokens",
            "output_tokens",
            "estimated_cost",
            "currency",
            "duration_ms",
            "created_at",
        )
    }
