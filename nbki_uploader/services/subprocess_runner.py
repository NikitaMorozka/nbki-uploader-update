from __future__ import annotations

import subprocess
from dataclasses import dataclass
 
 
@dataclass(frozen=True)
class CmdResult:
     argv: list[str]
     returncode: int
     stdout: str
     stderr: str
 
 
class CommandError(RuntimeError):
     def __init__(self, result: CmdResult):
         super().__init__(
             "Command failed "
             f"(code={result.returncode}): {' '.join(result.argv)}\n"
             f"stdout:\n{result.stdout}\n"
             f"stderr:\n{result.stderr}\n"
         )
         self.result = result
 
 
def run_checked(argv: list[str], *, cwd: str | None = None, timeout_s: int | None = None) -> CmdResult:
     p = subprocess.run(
         argv,
         cwd=cwd,
         text=True,
         capture_output=True,
         timeout=timeout_s,
         check=False,
     )
     res = CmdResult(argv=argv, returncode=p.returncode, stdout=p.stdout, stderr=p.stderr)
     if p.returncode != 0:
         raise CommandError(res)
     return res
 
