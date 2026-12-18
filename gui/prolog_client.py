"""Exchange JSON requests and verified states with SWI-Prolog."""

import json
import os
from pathlib import Path
import shutil
import subprocess


PROJECT = Path(__file__).resolve().parents[1]


class PrologError(RuntimeError):
    """A request could not be completed by SWI-Prolog."""


class PrologClient:
    def __init__(self):
        self.executable = shutil.which("swipl")
        if not self.executable:
            for variable in ("ProgramFiles", "ProgramFiles(x86)"):
                candidate = Path(os.environ.get(variable, "")) / "swipl/bin/swipl.exe"
                if candidate.is_file():
                    self.executable = str(candidate)
                    break
        if not self.executable:
            raise PrologError("SWI-Prolog was not found. Install it or add it to PATH.")

    def request(self, command, **data):
        try:
            response = subprocess.run(
                [
                    self.executable, "-q", "-s", str(PROJECT / "prolog" / "bridge.pl"),
                    "-g", "serve", "-t", "halt",
                ],
                input=json.dumps({"command": command, **data}),
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
                cwd=PROJECT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if response.returncode != 0:
                raise PrologError(response.stderr.strip() or "Prolog could not process the request.")
            return json.loads(response.stdout)
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            raise PrologError(str(error)) from error
