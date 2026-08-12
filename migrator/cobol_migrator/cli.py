"""cobol-migrate: Copilot-powered COBOL -> FastAPI/Vue migration + Azure deploy.

Subcommands
-----------
  analyze   Read-only modernization brief of the COBOL (no files written).
  migrate   Run the TDD migration via the Copilot CLI (writes the target app).
  test      Run the migrated backend's pytest suite.
  deploy    Provision + deploy to Azure (App Service + Function App + Azure SQL).
  all       migrate -> test -> deploy in one shot.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from cobol_migrator import __version__
from cobol_migrator.copilot_runner import CopilotNotFound, CopilotRunner
from cobol_migrator.deploy import deploy as azd_deploy
from cobol_migrator.prompts import explain_prompt, migration_prompt


def _repo_root() -> Path:
    return Path.cwd()


def _runner(args: argparse.Namespace, workdir: Path) -> CopilotRunner:
    return CopilotRunner(
        workdir=workdir,
        model=args.model,
        allow_dirs=[str(workdir / args.source), str(workdir / args.target)],
        stream=not args.quiet,
        dry_run=args.dry_run,
    )


def cmd_analyze(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    runner = _runner(args, root)
    return runner.run(explain_prompt(args.source), read_only=True)


def cmd_migrate(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    runner = _runner(args, root)
    print(f"Migrating COBOL in '{args.source}' -> '{args.target}' using model '{args.model}'")
    return runner.run(migration_prompt(args.source, args.target))


def cmd_test(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    backend = root / args.target / "backend"
    if not backend.exists():
        print(f"Backend not found at {backend}. Run 'migrate' first.", file=sys.stderr)
        return 2
    print(f"Running pytest in {backend}")
    return subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=str(backend)).returncode


def cmd_deploy(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    return azd_deploy(root, env_name=args.env, dry_run=args.dry_run)


def cmd_all(args: argparse.Namespace) -> int:
    for step in (cmd_migrate, cmd_test, cmd_deploy):
        rc = step(args)
        if rc != 0:
            print(f"Step '{step.__name__}' failed with rc={rc}", file=sys.stderr)
            return rc
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cobol-migrate",
        description="Copilot-powered COBOL -> FastAPI/Vue migration and Azure deployment.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    default_root = str(_repo_root())
    sub = p.add_subparsers(dest="command", required=True)

    def add_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--root", default=default_root, help="Repository root (default: auto-detected).")
        sp.add_argument("--source", default="legacy", help="Folder with COBOL source (default: legacy).")
        sp.add_argument("--target", default="app", help="Output folder for the migrated app (default: app).")
        sp.add_argument(
            "--model",
            default="claude-sonnet-4.5",
            help="Model for the Copilot CLI (e.g. claude-sonnet-4.5, gpt-5, auto).",
        )
        sp.add_argument("--quiet", action="store_true", help="Capture Copilot output instead of streaming.")
        sp.add_argument("--dry-run", action="store_true", help="Print actions without invoking Copilot/azd.")
        sp.add_argument("--env", default="storeops-dev", help="azd environment name for deploy.")

    for name, fn, help_text in (
        ("analyze", cmd_analyze, "Read-only modernization brief of the COBOL."),
        ("migrate", cmd_migrate, "Run the TDD migration via the Copilot CLI."),
        ("test", cmd_test, "Run the migrated backend pytest suite."),
        ("deploy", cmd_deploy, "Provision + deploy to Azure via azd."),
        ("all", cmd_all, "migrate -> test -> deploy."),
    ):
        sp = sub.add_parser(name, help=help_text)
        add_common(sp)
        sp.set_defaults(func=fn)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except CopilotNotFound as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
