from dataclasses import dataclass
from typing import Callable

from crewai_base.core.errors import AppError


@dataclass(frozen=True)
class Workflow:
    id: str
    version: str
    name: str
    description: str
    purpose: str
    execute: Callable


class Registry(dict[str, Workflow]):
    def register(self, workflow: Workflow):
        if workflow.id in self:
            raise ValueError(f"重复工作流：{workflow.id}")
        self[workflow.id] = workflow

    def require(self, workflow_id: str) -> Workflow:
        if workflow_id not in self:
            raise AppError("unknown_workflow", "工作流不存在", 404)
        return self[workflow_id]

    def catalog(self):
        return [
            {key: getattr(item, key) for key in ("id", "version", "name", "description", "purpose")}
            for item in self.values()
        ]
