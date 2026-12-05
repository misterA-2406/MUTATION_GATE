"""Cross-platform sandboxed subprocess execution helper for MutationGate.

Provides:
- Scrubbed environment variables (strips API keys, tokens, secrets)
- POSIX RLIMIT_CPU and RLIMIT_AS resource limits when available
- Process-group termination on timeout across POSIX and Windows
"""

import os
import signal
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional


_SENSITIVE_SUBSTRINGS = (
    "KEY", "TOKEN", "SECRET", "PASSWORD", "PASSWD", "CREDENTIAL",
    "AWS_", "OPENAI_", "ANTHROPIC_", "GEMINI_", "GOOGLE_", "AZURE_", "HF_",
    "RENDER_", "DATABASE_URL", "PGPASSWORD", "REDIS_",
)


@dataclass
class SandboxedRunResult:
    """Result of a single sandboxed subprocess execution."""
    returncode: Optional[int]
    stdout: str
    stderr: str
    timed_out: bool
    execution_time: float
    error: Optional[str] = None


def scrubbed_env(pythonpath: Optional[Path] = None, extra_env: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Build a scrubbed environment dictionary without credentials or API keys."""
    safe: Dict[str, str] = {}
    for k, v in os.environ.items():
        upper = k.upper()
        if any(tok in upper for tok in _SENSITIVE_SUBSTRINGS):
            continue
        safe[k] = v

    safe["PYTHONDONTWRITEBYTECODE"] = "1"
    safe["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    if pythonpath is not None:
        existing = safe.get("PYTHONPATH", "")
        safe["PYTHONPATH"] = f"{pythonpath}{os.pathsep}{existing}" if existing else str(pythonpath)

    if extra_env:
        safe.update(extra_env)
    return safe


def _posix_preexec(cpu_limit_s: int, mem_limit_mb: int):
    """Return a preexec_fn for POSIX that sets CPU/address-space limits and a new session."""
    def _apply():
        try:
            import resource
            resource.setrlimit(resource.RLIMIT_CPU, (cpu_limit_s, cpu_limit_s))
            mem_bytes = mem_limit_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
        except Exception:
            pass
    return _apply


def run_sandboxed_command(
    cmd: List[str],
    cwd: Path,
    timeout: int = 10,
    env: Optional[Dict[str, str]] = None,
    cpu_limit_s: int = 15,
    mem_limit_mb: int = 512,
) -> SandboxedRunResult:
    """Execute a command in a scrubbed, timeout-enforced subprocess with process-group cleanup."""
    t0 = time.time()
    use_env = env if env is not None else scrubbed_env(pythonpath=cwd)

    popen_kwargs: Dict[str, object] = {
        "cwd": str(cwd),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
        "env": use_env,
    }

    if os.name == "nt":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
    else:
        popen_kwargs["start_new_session"] = True
        popen_kwargs["preexec_fn"] = _posix_preexec(cpu_limit_s, mem_limit_mb)

    proc: Optional[subprocess.Popen] = None
    try:
        proc = subprocess.Popen(cmd, **popen_kwargs)  # type: ignore[arg-type]
        stdout, stderr = proc.communicate(timeout=timeout)
        return SandboxedRunResult(
            returncode=proc.returncode,
            stdout=stdout or "",
            stderr=stderr or "",
            timed_out=False,
            execution_time=round(time.time() - t0, 3),
        )
    except subprocess.TimeoutExpired:
        if proc is not None:
            _kill_process_tree(proc)
        return SandboxedRunResult(
            returncode=None,
            stdout="",
            stderr=f"Timed out after {timeout}s",
            timed_out=True,
            execution_time=round(time.time() - t0, 3),
        )
    except Exception as e:
        if proc is not None:
            _kill_process_tree(proc)
        return SandboxedRunResult(
            returncode=None,
            stdout="",
            stderr=str(e),
            timed_out=False,
            execution_time=round(time.time() - t0, 3),
            error=str(e),
        )


def _kill_process_tree(proc: subprocess.Popen) -> None:
    """Terminate a process and all its children cross-platform."""
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                timeout=5,
            )
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    try:
        proc.communicate(timeout=2)
    except Exception:
        pass
