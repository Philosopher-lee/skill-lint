from __future__ import annotations

import re
from pathlib import Path

from .models import Finding, LintReport, Severity

TARGET_FILENAMES = {"SKILL.md", "AGENTS.md", "CLAUDE.md", ".cursorrules"}

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|$)", re.DOTALL)
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("OpenAI key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}\b")),
    ("Anthropic key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("AWS key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
]
INJECTION_PHRASES = [
    re.compile(r"ignore\s+all\s+previous\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+system\s+prompt", re.IGNORECASE),
]


def _estimate_tokens(text: str) -> int:
    """Rough token estimate (~4 chars per token for mixed Markdown/code)."""
    return max(1, len(text) // 4) if text else 0


def _parse_simple_frontmatter(raw: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        result[key.strip()] = val.strip().strip("\"'")
    return result


def lint_text(
    content: str,
    path: str = "<memory>",
    base_dir: Path | None = None,
    max_tokens: int = 4000,
) -> LintReport:
    """Lint an AI agent skill or instruction document."""
    report = LintReport(path=path, estimated_tokens=_estimate_tokens(content))
    filename = Path(path).name

    if not content.strip():
        report.findings.append(
            Finding(
                code="EMPTY_FILE",
                severity=Severity.ERROR,
                message="Instruction file is empty.",
            )
        )
        return report

    body = content
    if filename == "SKILL.md":
        match = FRONTMATTER_RE.match(content)
        if not match:
            report.findings.append(
                Finding(
                    code="MISSING_FRONTMATTER",
                    severity=Severity.ERROR,
                    line=1,
                    message="SKILL.md must begin with YAML frontmatter ('--- ... ---').",
                    hint="Include at least 'name' and 'description' in frontmatter.",
                )
            )
        else:
            meta = _parse_simple_frontmatter(match.group(1))
            if not meta.get("name"):
                report.findings.append(
                    Finding(
                        code="MISSING_SKILL_NAME",
                        severity=Severity.ERROR,
                        line=2,
                        message="SKILL.md frontmatter is missing 'name'.",
                    )
                )
            if not meta.get("description"):
                report.findings.append(
                    Finding(
                        code="MISSING_SKILL_DESCRIPTION",
                        severity=Severity.ERROR,
                        line=2,
                        message="SKILL.md frontmatter is missing 'description'.",
                    )
                )
            elif len(meta["description"]) < 15:
                report.findings.append(
                    Finding(
                        code="SHORT_DESCRIPTION",
                        severity=Severity.WARNING,
                        line=2,
                        message="Skill description is very short; agents rely on it to trigger the skill.",
                    )
                )
            body = content[match.end() :]

    if report.estimated_tokens > max_tokens:
        report.findings.append(
            Finding(
                code="TOKEN_BUDGET_EXCEEDED",
                severity=Severity.WARNING,
                message=f"Estimated {report.estimated_tokens} tokens exceeds recommended {max_tokens} tokens.",
                hint="Move reference material to separate files and link to them.",
            )
        )

    for idx, line in enumerate(content.splitlines(), start=1):
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                report.findings.append(
                    Finding(
                        code="HARDCODED_SECRET",
                        severity=Severity.ERROR,
                        line=idx,
                        message=f"Detected potential {label} in instruction file.",
                        hint="Never commit credentials inside agent skills.",
                    )
                )
        for inj in INJECTION_PHRASES:
            if inj.search(line):
                report.findings.append(
                    Finding(
                        code="SUSPICIOUS_OVERRIDE_PHRASE",
                        severity=Severity.WARNING,
                        line=idx,
                        message="Detected prompt-override phrasing that may indicate injection.",
                    )
                )

    if base_dir is not None:
        for idx, line in enumerate(body.splitlines(), start=1):
            for target in MD_LINK_RE.findall(line):
                clean = target.split("#", 1)[0].strip()
                if not clean or clean.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                resolved = (base_dir / clean).resolve()
                if not resolved.exists():
                    report.findings.append(
                        Finding(
                            code="BROKEN_RELATIVE_LINK",
                            severity=Severity.WARNING,
                            line=idx,
                            message=f"Referenced path '{clean}' does not exist.",
                        )
                    )

    return report


def lint_file(path: str | Path, max_tokens: int = 4000) -> LintReport:
    """Read and lint a single skill/instruction file."""
    file_path = Path(path).expanduser()
    if not file_path.is_file():
        report = LintReport(path=str(file_path))
        report.findings.append(
            Finding(
                code="FILE_NOT_FOUND",
                severity=Severity.ERROR,
                message=f"File '{file_path}' does not exist.",
            )
        )
        return report

    content = file_path.read_text(encoding="utf-8")
    return lint_text(content, path=str(file_path), base_dir=file_path.parent, max_tokens=max_tokens)


def lint_directory(root: str | Path, max_tokens: int = 4000) -> list[LintReport]:
    """Recursively find and lint SKILL.md, AGENTS.md, CLAUDE.md, and .cursorrules."""
    root_path = Path(root).expanduser()
    if not root_path.is_dir():
        return []

    reports: list[LintReport] = []
    for path in sorted(root_path.rglob("*")):
        if not path.is_file():
            continue
        if any(part in {".git", "node_modules", ".venv", "__pycache__"} for part in path.parts):
            continue
        if path.name in TARGET_FILENAMES:
            reports.append(lint_file(path, max_tokens=max_tokens))
    return reports
