# skill-lint

Zero-dependency Python linter and auditor for AI agent skill and instruction files (`SKILL.md`, `AGENTS.md`, `CLAUDE.md`, `.cursorrules`).

## Features

- **YAML Frontmatter Validation**: Ensures `SKILL.md` includes `name` and meaningful `description` metadata.
- **Token Budget Checks**: Estimates token usage and warns when instruction files grow too large.
- **Broken Link Detection**: Flags broken relative Markdown links to helper scripts or references.
- **Security & Secret Scanning**: Detects accidentally committed API keys/tokens (`sk-...`, `ghp_...`, `AKIA...`) and suspicious prompt-override phrases.
- **CI Ready**: `--strict` and `--json` flags for automated PR checks.

## Installation

```bash
pip install skill-lint
```

## Quick Start

```bash
# Scan current repository recursively
skill-lint

# Lint a specific SKILL.md in strict CI mode with JSON output
skill-lint path/to/SKILL.md --strict --json
```

## License

MIT — see [LICENSE](LICENSE).
