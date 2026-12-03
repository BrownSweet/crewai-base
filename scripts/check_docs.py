"""Check owned-directory contracts, local Markdown links, layering and removed integrations."""

import ast
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SKIP = {
    ".git",
    ".idea",
    ".venv",
    "node_modules",
    "dist",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "data",
    "uploads",
    ".crewai-test-storage",
    "playwright-report",
    "test-results",
}
HEADINGS = ["职责", "内容", "依赖", "入口", "扩展", "验证"]


def owned(path):
    relative = path.relative_to(ROOT)
    if any(part in SKIP or part.endswith(".egg-info") for part in relative.parts):
        return False
    return not str(relative).startswith(".agents/skills/")


def check(root=ROOT):
    errors = []
    for directory in [root, *root.rglob("*")]:
        if not directory.is_dir() or not owned(directory):
            continue
        readme = directory / "README.md"
        if not readme.is_file():
            errors.append(f"缺少目录说明：{directory.relative_to(root)}/README.md")
            continue
        content = readme.read_text()
        for heading in HEADINGS:
            if heading not in content:
                errors.append(f"{readme.relative_to(root)} 缺少：{heading}")
    for file in root.rglob("*.md"):
        if not owned(file):
            continue
        # Inline links only; external links are references and are not fetched in offline checks.
        for link in re.findall(r"\[[^\]]*\]\(([^\s)]+)\)", file.read_text()):
            if "://" in link or link.startswith(("#", "mailto:")):
                continue
            target = unquote(link.split("#")[0]).strip("<>")
            if target and not (file.parent / target).exists():
                errors.append(f"失效链接：{file.relative_to(root)} -> {target}")
    for file in (root / "src/crewai_base").rglob("*.py"):
        relative = file.relative_to(root / "src/crewai_base")
        if relative.parts[0] in {"bootstrap.py", "main.py", "examples"}:
            continue
        for node in ast.walk(ast.parse(file.read_text())):
            imports = (
                [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else []
            )
            if any(name.startswith("crewai_base.examples") for name in imports):
                errors.append(f"公共层反向依赖示例：{relative}")
    forbidden = ("jiami_agent", "telethon", "bitget", "longbridge", "binance")
    for file in [
        *root.glob("pyproject.toml"),
        *(root / "src").rglob("*.py"),
        *(root / "web/src").rglob("*.ts"),
        *(root / "web/src").rglob("*.vue"),
    ]:
        if any(word in file.read_text().lower() for word in forbidden):
            errors.append(f"发现来源业务依赖：{file.relative_to(root)}")
    return errors


if __name__ == "__main__":
    issues = check()
    if issues:
        print("\n".join(issues))
        raise SystemExit(1)
    print("目录说明、文档链接、依赖方向与业务清理检查通过")
