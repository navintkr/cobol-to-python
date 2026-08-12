"""Thin wrapper around the GitHub Copilot CLI (`copilot`).

Runs Copilot in non-interactive (`-p`) mode with a caller-selected model so the
migration is scriptable and repeatable. Model of our choice == `--model`.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


class CopilotNotFound(RuntimeError):
    pass


@dataclass
class CopilotRunner:
    """Builds and executes `copilot` CLI invocations."""

    workdir: Path
    model: str = "auto"
    # Extra directories Copilot may read/write during the migration.
    allow_dirs: list[str] = field(default_factory=list)
    # Stream Copilot's output live to the console (great for demos).
    stream: bool = True
    dry_run: bool = False
    binary: str = "copilot"

    def ensure_available(self) -> str:
        path = shutil.which(self.binary)
        if not path:
            raise CopilotNotFound(
                "The 'copilot' CLI was not found on PATH. Install GitHub Copilot "
                "CLI (npm i -g @github/copilot) and run 'copilot login'."
            )
        return path

    def build_command(self, prompt: str, *, read_only: bool = False) -> list[str]:
        cmd: list[str] = [
            self.binary,
            "-C",
            str(self.workdir),
            "--model",
            self.model,
            "--allow-all-tools",
            "--no-color",
        ]
        # Grant file access to the workspace and any extra directories.
        for d in [str(self.workdir), *self.allow_dirs]:
            cmd += ["--add-dir", d]
        if read_only:
            # Analysis only: let the model read/search but not edit files.
            cmd += ["--excluded-tools", "write,edit,create,shell"]
        cmd += ["-p", prompt]
        return cmd

    def run(self, prompt: str, *, read_only: bool = False) -> int:
        self.ensure_available()
        cmd = self.build_command(prompt, read_only=read_only)
        # cmd ends with ["-p", prompt]; drop both for a readable echo.
        printable = " ".join(_quote(c) for c in cmd[:-2]) + ' -p "<prompt>"'
        print(f"\n>>> {printable}\n")
        if self.dry_run:
            print("[dry-run] Copilot not invoked. Prompt was:\n")
            print(prompt)
            return 0
        proc = subprocess.run(
            cmd,
            cwd=str(self.workdir),
            text=True,
            capture_output=not self.stream,
        )
        if not self.stream and proc.stdout:
            print(proc.stdout)
        return proc.returncode


def _quote(token: str) -> str:
    return f'"{token}"' if " " in token else token
