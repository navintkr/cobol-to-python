"""Azure deployment orchestration for the migrated app.

Wraps the Azure Developer CLI (`azd`) so the same tool that runs the migration
can also provision Azure SQL, App Service (FastAPI + Vue) and a Function App,
then push code -- swapping the DB2 connection for the Azure SQL one.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class AzdNotFound(RuntimeError):
    pass


def _run(cmd: list[str], cwd: Path) -> int:
    print(f"\n>>> {' '.join(cmd)}\n")
    return subprocess.run(cmd, cwd=str(cwd), text=True).returncode


def ensure_azd() -> str:
    path = shutil.which("azd")
    if not path:
        raise AzdNotFound(
            "The Azure Developer CLI (azd) was not found on PATH. "
            "Install from https://aka.ms/azd-install."
        )
    return path


def deploy(project_root: Path, env_name: str = "storeops-dev", dry_run: bool = False) -> int:
    """Provision + deploy with `azd up` (idempotent)."""
    ensure_azd()
    if dry_run:
        print(f"[dry-run] azd up --environment {env_name} in {project_root}")
        return 0
    # Create the env if it does not exist (ignore failure if it already does).
    _run(["azd", "env", "new", env_name, "--no-prompt"], project_root)
    return _run(["azd", "up", "--environment", env_name], project_root)


def down(project_root: Path, env_name: str = "storeops-dev", purge: bool = True) -> int:
    ensure_azd()
    cmd = ["azd", "down", "--environment", env_name, "--force"]
    if purge:
        cmd.append("--purge")
    return _run(cmd, project_root)
