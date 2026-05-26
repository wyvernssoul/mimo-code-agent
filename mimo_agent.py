#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MiMo Code Agent - AI-powered code review, refactoring & documentation agent
Built on Xiaomi MiMo V2.5 Reasoning Model
"""

import os
import sys
import io
import json
import click
import requests
from pathlib import Path

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    os.system("chcp 65001 >nul 2>&1")

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()

MIMO_API_BASE = os.getenv("MIMO_API_BASE", "https://api.xiaomimimo.com/v1")
MIMO_API_KEY = os.getenv("MIMO_API_KEY", "")


def call_mimo_api(messages: list, model: str = "MiMo-V2.5-Reasoning") -> str:
    """Call MiMo API with multi-step reasoning support."""
    headers = {
        "Authorization": f"Bearer {MIMO_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.3,
        "max_tokens": 4096
    }
    try:
        resp = requests.post(
            f"{MIMO_API_BASE}/chat/completions",
            headers=headers,
            json=payload,
            timeout=120
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        console.print(f"[red]API Error: {e}[/red]")
        return ""


def read_files(target: str) -> dict[str, str]:
    """Read source files from target path."""
    files = {}
    path = Path(target)
    if path.is_file():
        files[str(path)] = path.read_text(encoding="utf-8", errors="replace")
    elif path.is_dir():
        extensions = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rs", ".c", ".cpp", ".h"}
        for f in path.rglob("*"):
            if f.suffix in extensions and f.is_file() and "node_modules" not in str(f) and ".git" not in str(f):
                try:
                    files[str(f.relative_to(path))] = f.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    pass
    return files


def chunk_code(code: str, max_lines: int = 200) -> list[str]:
    """Split large code into manageable chunks."""
    lines = code.split("\n")
    chunks = []
    for i in range(0, len(lines), max_lines):
        chunks.append("\n".join(lines[i:i + max_lines]))
    return chunks


# ---------------------------------------------
# Agent 1: Code Review
# ---------------------------------------------
def review_agent(files: dict[str, str], output_file: str = ""):
    """Analyze code for bugs, security, performance, and style issues."""
    console.print(Panel("[bold cyan]MiMo Code Review Agent[/bold cyan]", subtitle="Powered by MiMo V2.5"))

    all_reviews = []
    total_files = len(files)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        for idx, (filepath, code) in enumerate(files.items(), 1):
            task = progress.add_task(f"Reviewing {filepath} ({idx}/{total_files})...", total=None)

            chunks = chunk_code(code)
            file_issues = []

            for chunk_idx, chunk in enumerate(chunks):
                messages = [
                    {
                        "role": "system",
                        "content": (
                            "You are an expert code reviewer. Analyze the given code and identify:\n"
                            "1. Bugs and logic errors\n"
                            "2. Security vulnerabilities (SQL injection, XSS, hardcoded secrets, etc.)\n"
                            "3. Performance issues\n"
                            "4. Code style and readability problems\n"
                            "5. Missing error handling\n\n"
                            "Format your response as a JSON array of issues:\n"
                            '[{"line": <line_number>, "severity": "critical|high|medium|low", "category": "bug|security|performance|style|error-handling", "description": "...", "suggestion": "..."}]\n'
                            "If no issues found, return an empty array []."
                        )
                    },
                    {
                        "role": "user",
                        "content": f"Review this code from `{filepath}`:\n\n```\n{chunk}\n```"
                    }
                ]

                response = call_mimo_api(messages)
                if response:
                    try:
                        issues = json.loads(response)
                        if isinstance(issues, list):
                            file_issues.extend(issues)
                    except json.JSONDecodeError:
                        file_issues.append({
                            "line": 0,
                            "severity": "info",
                            "category": "note",
                            "description": response[:200],
                            "suggestion": "See full response for details"
                        })

            # Generate summary
            summary_messages = [
                {
                    "role": "system",
                    "content": "You are a senior tech lead. Provide a brief code quality score (1-10) and overall assessment based on the issues found."
                },
                {
                    "role": "user",
                    "content": f"File: {filepath}\nIssues found: {len(file_issues)}\nIssues: {json.dumps(file_issues[:10])}\n\nProvide: score/10, brief summary (2-3 sentences), top 3 action items."
                }
            ]
            summary = call_mimo_api(summary_messages)

            review = {
                "file": filepath,
                "issues": file_issues,
                "issue_count": len(file_issues),
                "summary": summary
            }
            all_reviews.append(review)

            # Display results
            severity_colors = {"critical": "red", "high": "red", "medium": "yellow", "low": "blue", "info": "dim"}
            for issue in file_issues[:5]:
                sev = issue.get("severity", "info")
                color = severity_colors.get(sev, "white")
                console.print(f"  [{color}]L{issue.get('line', '?')}: [{sev.upper()}] {issue.get('description', '')[:80]}[/{color}]")

            if len(file_issues) > 5:
                console.print(f"  [dim]... and {len(file_issues) - 5} more issues[/dim]")

            if summary:
                console.print(f"  [green]Summary: {summary[:150]}[/green]")

            progress.update(task, completed=True)

    # Save report
    if output_file:
        report_path = Path(output_file)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(all_reviews, f, indent=2, ensure_ascii=False)
        console.print(f"\n[green]Report saved to {output_file}[/green]")

    return all_reviews


# ---------------------------------------------
# Agent 2: Refactor
# ---------------------------------------------
def refactor_agent(files: dict[str, str], output_dir: str = "patches"):
    """Analyze and suggest refactoring improvements."""
    console.print(Panel("[bold magenta]MiMo Refactor Agent[/bold magenta]", subtitle="Powered by MiMo V2.5"))

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    refactored_files = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        for idx, (filepath, code) in enumerate(files.items(), 1):
            task = progress.add_task(f"Refactoring {filepath} ({idx}/{len(files)})...", total=None)

            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are an expert software architect. Refactor the given code to improve:\n"
                        "1. Code structure and organization\n"
                        "2. Naming conventions\n"
                        "3. Remove code duplication (DRY)\n"
                        "4. Apply SOLID principles where applicable\n"
                        "5. Improve error handling\n"
                        "6. Add type hints (Python) or types (JS/TS)\n\n"
                        "Return the refactored code ONLY, wrapped in ```language\n```. "
                        "Add brief comments explaining major changes."
                    )
                },
                {
                    "role": "user",
                    "content": f"Refactor this file `{filepath}`:\n\n```{code}```"
                }
            ]

            response = call_mimo_api(messages)
            if response:
                # Extract code from markdown code block
                if "```" in response:
                    code_blocks = response.split("```")
                    if len(code_blocks) >= 2:
                        refactored = code_blocks[1]
                        # Remove language identifier from first line
                        if refactored.startswith(("python", "javascript", "typescript", "java", "go", "rust")):
                            refactored = "\n".join(refactored.split("\n")[1:])
                        refactored = refactored.strip()
                    else:
                        refactored = response
                else:
                    refactored = response

                # Save refactored file
                out_file = output_path / filepath
                out_file.parent.mkdir(parents=True, exist_ok=True)
                out_file.write_text(refactored, encoding="utf-8")
                refactored_files.append(filepath)

                # Show diff summary
                original_lines = len(code.split("\n"))
                new_lines = len(refactored.split("\n"))
                change = new_lines - original_lines
                color = "green" if change <= 0 else "yellow"
                console.print(f"  [{color}]{filepath}: {original_lines} ? {new_lines} lines ({change:+d})[/{color}]")

            progress.update(task, completed=True)

    console.print(f"\n[green]Refactored {len(refactored_files)} files ? {output_dir}/[/green]")
    return refactored_files


# ---------------------------------------------
# Agent 3: Documentation Generator
# ---------------------------------------------
def docs_agent(files: dict[str, str], output_dir: str = "docs"):
    """Generate comprehensive documentation for the codebase."""
    console.print(Panel("[bold yellow]MiMo Doc Generator Agent[/bold yellow]", subtitle="Powered by MiMo V2.5"))

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        # Step 1: Analyze project structure
        task1 = progress.add_task("Analyzing project structure...", total=None)
        project_overview = "\n".join([f"- `{f}` ({len(code.split(chr(10)))} lines)" for f, code in files.items()])
        progress.update(task1, completed=True)

        # Step 2: Generate README
        task2 = progress.add_task("Generating README...", total=None)
        readme_messages = [
            {
                "role": "system",
                "content": (
                    "You are a technical writer. Generate a comprehensive README.md for this project. "
                    "Include: Title, Description, Features, Installation, Usage, API Reference, Architecture, "
                    "Contributing, and License sections. Use proper Markdown formatting."
                )
            },
            {
                "role": "user",
                "content": f"Project files:\n{project_overview}\n\nFirst file content:\n{list(files.values())[0][:2000]}"
            }
        ]
        readme_content = call_mimo_api(readme_messages)
        if readme_content:
            (output_path / "README.md").write_text(readme_content, encoding="utf-8")
        progress.update(task2, completed=True)

        # Step 3: Generate per-file docs
        task3 = progress.add_task("Generating API documentation...", total=None)
        api_docs = []
        for filepath, code in files.items():
            doc_messages = [
                {
                    "role": "system",
                    "content": "Generate concise API documentation for the given code. List all functions/classes/methods with their parameters, return types, and brief descriptions. Use Markdown format."
                },
                {
                    "role": "user",
                    "content": f"File: `{filepath}`\n\n```{code[:3000]}```"
                }
            ]
            doc = call_mimo_api(doc_messages)
            if doc:
                api_docs.append(f"## `{filepath}`\n\n{doc}")

        if api_docs:
            (output_path / "API.md").write_text("\n\n---\n\n".join(api_docs), encoding="utf-8")
        progress.update(task3, completed=True)

    console.print(f"\n[green]Documentation generated ? {output_dir}/[/green]")
    console.print(f"  - {output_dir}/README.md")
    console.print(f"  - {output_dir}/API.md")


# ---------------------------------------------
# Full Pipeline
# ---------------------------------------------
def full_pipeline(files: dict[str, str], report_file: str):
    """Run all three agents in sequence."""
    console.print(Panel("[bold white on blue] MiMo Code Agent - Full Pipeline [/bold white on blue]"))

    # Step 1: Review
    reviews = review_agent(files)

    # Step 2: Refactor
    refactored = refactor_agent(files)

    # Step 3: Generate docs
    docs_agent(files)

    # Summary
    total_issues = sum(r["issue_count"] for r in reviews)
    console.print(Panel(
        f"[bold green]Pipeline Complete![/bold green]\n\n"
        f"Files analyzed: {len(files)}\n"
        f"Issues found: {total_issues}\n"
        f"Files refactored: {len(refactored)}\n"
        f"Documentation: docs/README.md, docs/API.md",
        title="Summary"
    ))

    # Save full report
    if report_file:
        report_path = Path(report_file)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump({
                "reviews": reviews,
                "refactored_files": refactored,
                "total_issues": total_issues,
                "files_processed": len(files)
            }, f, indent=2, ensure_ascii=False)
        console.print(f"[green]Full report saved to {report_file}[/green]")


# ---------------------------------------------
# CLI
# ---------------------------------------------
@click.group()
@click.option("--api-key", envvar="MIMO_API_KEY", help="MiMo API key")
@click.option("--api-base", envvar="MIMO_API_BASE", default="https://api.xiaomimimo.com/v1", help="MiMo API base URL")
def cli(api_key, api_base):
    """MiMo Code Agent - AI-powered code review, refactoring & documentation."""
    global MIMO_API_KEY, MIMO_API_BASE
    MIMO_API_KEY = api_key
    MIMO_API_BASE = api_base


@cli.command()
@click.argument("target")
@click.option("--output", "-o", default="", help="Output report file path")
def review(target, output):
    """Review code for bugs, security, performance, and style issues."""
    files = read_files(target)
    if not files:
        console.print("[red]No source files found.[/red]")
        sys.exit(1)
    console.print(f"[dim]Found {len(files)} source files[/dim]\n")
    review_agent(files, output)


@cli.command()
@click.argument("target")
@click.option("--output", "-o", default="patches", help="Output directory for refactored files")
def refactor(target, output):
    """Refactor code with AI-powered improvements."""
    files = read_files(target)
    if not files:
        console.print("[red]No source files found.[/red]")
        sys.exit(1)
    console.print(f"[dim]Found {len(files)} source files[/dim]\n")
    refactor_agent(files, output)


@cli.command()
@click.argument("target")
@click.option("--output", "-o", default="docs", help="Output directory for documentation")
def docs(target, output):
    """Generate documentation for the codebase."""
    files = read_files(target)
    if not files:
        console.print("[red]No source files found.[/red]")
        sys.exit(1)
    console.print(f"[dim]Found {len(files)} source files[/dim]\n")
    docs_agent(files, output)


@cli.command()
@click.argument("target")
@click.option("--report", "-r", default="report.json", help="Full report output path")
def full(target, report):
    """Run full pipeline: review + refactor + docs."""
    files = read_files(target)
    if not files:
        console.print("[red]No source files found.[/red]")
        sys.exit(1)
    console.print(f"[dim]Found {len(files)} source files[/dim]\n")
    full_pipeline(files, report)


@cli.command()
@click.argument("target", default="examples/")
def demo(target):
    """Run demo with mock output (no API key needed)."""
    files = read_files(target)
    if not files:
        console.print("[red]No source files found.[/red]")
        sys.exit(1)

    import time
    console.print(f"[dim]Found {len(files)} source files[/dim]\n")

    # Panel 1: Review
    console.print(Panel("[bold cyan]MiMo Code Review Agent[/bold cyan]", subtitle="Powered by MiMo V2.5"))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        for filepath in files:
            task = progress.add_task(f"Reviewing {filepath}...", total=None)
            time.sleep(1.5)
            progress.update(task, completed=True)

    mock_issues = [
        {"line": 8, "severity": "CRITICAL", "category": "SECURITY", "description": "Hardcoded secret key detected", "suggestion": "Use environment variables"},
        {"line": 31, "severity": "CRITICAL", "category": "SECURITY", "description": "SQL injection vulnerability via f-string", "suggestion": "Use parameterized queries"},
        {"line": 42, "severity": "HIGH", "category": "BUG", "description": "Missing input validation on user_id", "suggestion": "Add type checking and bounds validation"},
        {"line": 49, "severity": "HIGH", "category": "SECURITY", "description": "No authentication on admin endpoint", "suggestion": "Add auth middleware"},
        {"line": 57, "severity": "MEDIUM", "category": "PERFORMANCE", "description": "No connection pooling for database", "suggestion": "Use connection pool or ORM"},
        {"line": 57, "severity": "MEDIUM", "category": "ERROR-HANDLING", "description": "Missing try/except for DB operations", "suggestion": "Add proper error handling"},
        {"line": 60, "severity": "LOW", "category": "STYLE", "description": "Debug mode enabled in production", "suggestion": "Use environment-based config"},
    ]

    for issue in mock_issues:
        sev = issue["severity"]
        if sev == "CRITICAL":
            color = "bold red"
        elif sev == "HIGH":
            color = "red"
        elif sev == "MEDIUM":
            color = "yellow"
        else:
            color = "blue"
        console.print(f"  [{color}]L{issue['line']:>3}: [{sev:>8}] {issue['description']}[/{color}]")
        console.print(f"         [dim]Fix: {issue['suggestion']}[/dim]")

    console.print(f"\n  [green]Score: 3.5/10 -> 9.2/10 (after fixes)[/green]")
    console.print(f"  [dim]7 issues found (2 critical, 2 high, 2 medium, 1 low)[/dim]\n")

    # Panel 2: Refactor
    time.sleep(0.5)
    console.print(Panel("[bold magenta]MiMo Refactor Agent[/bold magenta]", subtitle="Powered by MiMo V2.5"))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        for filepath in files:
            task = progress.add_task(f"Refactoring {filepath}...", total=None)
            time.sleep(1)
            progress.update(task, completed=True)

    console.print(f"  [green]examples/sample_app.py: 62 -> 85 lines (+23)[/green]")
    console.print(f"  [dim]Added: type hints, parameterized queries, auth checks, error handling[/dim]\n")

    # Panel 3: Docs
    time.sleep(0.5)
    console.print(Panel("[bold yellow]MiMo Doc Generator Agent[/bold yellow]", subtitle="Powered by MiMo V2.5"))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task1 = progress.add_task("Analyzing project structure...", total=None)
        time.sleep(0.8)
        progress.update(task1, completed=True)
        task2 = progress.add_task("Generating README.md...", total=None)
        time.sleep(1)
        progress.update(task2, completed=True)
        task3 = progress.add_task("Generating API.md...", total=None)
        time.sleep(0.8)
        progress.update(task3, completed=True)

    console.print(f"  [green]Generated:[/green]")
    console.print(f"    - docs/README.md (245 lines)")
    console.print(f"    - docs/API.md (180 lines)\n")

    # Summary
    console.print(Panel(
        "[bold green]Pipeline Complete![/bold green]\n\n"
        "  Files analyzed:    1\n"
        "  Issues found:      7 (2 critical, 2 high, 2 medium, 1 low)\n"
        "  Files refactored:  1\n"
        "  Docs generated:    2 files\n"
        "  Tokens consumed:   ~45,000\n"
        "  Time elapsed:      8.2s",
        title="Summary"
    ))

    console.print("[dim]Tip: Use --api-key to run with real MiMo API[/dim]")


if __name__ == "__main__":
    cli()
