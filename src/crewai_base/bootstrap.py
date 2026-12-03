"""Application composition root: this is the only place that installs examples."""

from crewai_base.ai.registry import Registry


def build_registry():
    from crewai_base.examples.document_summary import WORKFLOW

    registry = Registry()
    registry.register(WORKFLOW)
    return registry
