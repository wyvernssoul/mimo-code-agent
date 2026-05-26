# MiMo Code Agent

> AI-powered code review, refactoring & documentation agent built on [Xiaomi MiMo](https://mimo.xiaomi.com/) V2.5

A multi-agent CLI tool that leverages Xiaomi MiMo's flagship reasoning model to perform automated code reviews, intelligent refactoring, and comprehensive documentation generation — all through a single command-line interface.

## What It Does

MiMo Code Agent solves the problem of **slow, inconsistent code reviews** and **outdated documentation** in fast-moving dev teams. It uses MiMo's long-chain reasoning capabilities to:

1. **Code Review Agent** — Scans code for bugs, security vulnerabilities, performance issues, and style violations. Generates detailed review reports with actionable suggestions.
2. **Refactor Agent** — Analyzes code structure, identifies tech debt, and generates refactoring PRs with before/after comparisons.
3. **Doc Generator Agent** — Auto-generates README, API docs, and inline comments by understanding code context and intent.

## Architecture

```
+-------------------------------------------------+
¦               MiMo Code Agent CLI                ¦
+-------------------------------------------------¦
¦  Review   ¦   Refactor    ¦   Doc Generator     ¦
¦  Agent    ¦   Agent       ¦   Agent             ¦
+-------------------------------------------------¦
¦           MiMo API (V2.5 Reasoning)             ¦
+-------------------------------------------------¦
¦           File System / Git Integration         ¦
+-------------------------------------------------+
```

Each agent operates as an independent pipeline:
- **Input**: Code files, git diff, or project directory
- **Processing**: Multi-step reasoning via MiMo API (analyze ? plan ? generate ? verify)
- **Output**: Review reports, refactored code patches, or documentation files

## Usage

```bash
# Install
pip install -r requirements.txt

# Set your MiMo API key
export MIMO_API_KEY="your-api-key-here"

# Code Review
python mimo_agent.py review src/

# Auto-Refactor
python mimo_agent.py refactor src/main.py --output patches/

# Generate Documentation
python mimo_agent.py docs src/ --output docs/

# Full Pipeline (review + refactor + docs)
python mimo_agent.py full src/ --report report.md
```

## Example Output

### Code Review
```
[REVIEW] src/auth.py
  L23: Hardcoded secret key ? Use environment variable
  L45: SQL injection risk ? Use parameterized queries
  L67: Missing error handling ? Add try/except block
  Score: 6.5/10 ? 9.2/10 (after fixes)
```

### Token Consumption
This agent consumes approximately **~2M tokens/day** in a typical 10-person team setup, making it an ideal use case for MiMo's Token Plan.

## Built With

- **MiMo V2.5 Reasoning Model** — Long-chain reasoning for deep code understanding
- **Python 3.10+** — CLI framework and file processing
- **GitPython** — Git integration for diff analysis and PR generation

## License

MIT
