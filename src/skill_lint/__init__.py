"""skill-lint: Validate, lint, and audit AI agent skill and instruction files."""

from .linter import lint_directory, lint_file, lint_text
from .models import Finding, LintReport, Severity

__version__ = "0.1.0"

__all__ = [
    "Finding",
    "LintReport",
    "Severity",
    "__version__",
    "lint_directory",
    "lint_file",
    "lint_text",
]
