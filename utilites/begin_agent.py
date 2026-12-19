import subprocess, json, platform, shutil, socket, sys, os
from pathlib import Path
import urllib.request

BASE_DIR              = Path(__file__).resolve().parent.parent
CLASSIFIER_SOUL       = (BASE_DIR / "agent" / "classifier" / "classifier.soul")
TRANSLATOR_SOUL       = (BASE_DIR / "agent" / "translator" / "translator.soul")
AGENT_SOUL            = (BASE_DIR / "agent" / "system.soul")
CHAT_HISTORY          = (BASE_DIR / "agent" / "agent_history.hist")
CLASSIFIER_HISTORY    = (BASE_DIR / "agent" / "classifier" / "classifier_history.hist")
TRANSLATOR_HISTORY    = (BASE_DIR / "agent" / "translator" / "translator_history.hist")

def validate_history_files() -> tuple[bool, str]:
    """
        Checks if all history files are available. if not, resets them

        returns a tuple (validated:bool, description:str)
    """
    validated = CLASSIFIER_HISTORY.is_file() and TRANSLATOR_HISTORY.is_file() and CHAT_HISTORY.is_file()
    if validated:   return (True, "Every file existed.")
    else:
        # First deleting all of history files if some of them are still not deleted
        CLASSIFIER_HISTORY.unlink(True)
        TRANSLATOR_HISTORY.unlink(True)
        CHAT_HISTORY.unlink(True)
        # Create blank history files
        CLASSIFIER_HISTORY.write_text("")
        TRANSLATOR_HISTORY.write_text("")
        CHAT_HISTORY.write_text("")
        
        return (True, "Restarted history. Some files were missing")

def validate_soul_files() -> tuple[bool, str]:
    """
        Checks if all soul files are available. if not, quits

        returns a tuple (validated:bool, description:str)
    """
    validated = CLASSIFIER_SOUL.is_file() and TRANSLATOR_SOUL.is_file() and AGENT_SOUL.is_file()
    if validated:   return (True,  "Every file existed.")
    else:           return (False, "Some souls were missing. You can't run agent without them")

def add_machine_data() -> None:
    """Collect a rich, privacy-safe snapshot of the user's machine and environment.

    Includes OS, hardware (CPU/RAM/GPU), disks, network, Python environment,
    installed packages, Git status, Ollama server status + models, a shallow
    directory tree, and redacted environment variables.

    Args:
        focus_path: Directory to inspect instead of the current working directory.
    """
    MAX_CHARS = 6000
    out = []

    try:
        cwd = BASE_DIR
    except Exception:
        cwd = Path.cwd()

    # ---------- OS / user / network ----------
    try:
        ip = socket.gethostbyname(socket.gethostname())
    except Exception:
        ip = "unknown"
    out.append(
        f"=== SYSTEM ===\n"
        f"OS: {platform.system()} {platform.release()} ({platform.version()})\n"
        f"Arch: {platform.machine()} | Processor: {platform.processor() or 'unknown'}\n"
        f"Hostname: {socket.gethostname()} | User: {os.environ.get('USERNAME') or os.environ.get('USER') or 'unknown'}\n"
        f"LAN IP: {ip}\n"
        f"CWD: {cwd}"
    )

    # ---------- RAM / GPU / Git / Network commands (single loop) ----------
    cmds = []
    if os.name == "nt":
        cmds = [
            ("RAM", ["powershell", "-NoProfile", "-Command",
                     "$m=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB; "
                     "$f=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB; "
                     "'{0:N1} GB total, {1:N1} GB free' -f $m,$f"]),
            ("GPU", ["powershell", "-NoProfile", "-Command",
                     "Get-CimInstance Win32_VideoController | ForEach-Object { "
                     "$_.Name + ' (' + [math]::Round($_.AdapterRAM/1GB,1) + ' GB)' }"]),
            ("CPU", ["powershell", "-NoProfile", "-Command",
                     "$c=Get-CimInstance Win32_Processor; "
                     "($c | Measure-Object -Property NumberOfLogicalProcessors -Sum).Sum.ToString() + ' logical cores, ' + $c[0].Name"]),
        ]
    else:
        cmds = [
            ("RAM", ["sh", "-c", "free -h 2>/dev/null || true"]),
            ("GPU", ["sh", "-c", "lspci 2>/dev/null | grep -iE 'vga|3d|display' || true"]),
            ("CPU", ["sh", "-c", "nproc 2>/dev/null; grep -m1 'model name' /proc/cpuinfo 2>/dev/null || true"]),
        ]

    for label, cmd in cmds:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=3.0,
                               encoding="utf-8", errors="replace")
            val = (r.stdout or r.stderr or "").strip().replace("\n", ", ")
            out.append(f"{label}: {val[:300] or 'unknown'}")
        except Exception as e:
            out.append(f"{label}: unavailable ({type(e).__name__})")

    # psutil overrides if installed
    try:
        import psutil  # type: ignore
        vm = psutil.virtual_memory()
        out.append(
            f"RAM (psutil): {vm.total/1024**3:.1f} GB total, "
            f"{vm.available/1024**3:.1f} GB free, "
            f"{psutil.cpu_count(logical=True)} logical cores"
        )
    except Exception:
        pass

    # ---------- Disk ----------
    try:
        d = shutil.disk_usage(cwd.anchor or "/")
        out.append(
            f"Disk ({cwd.anchor or '/'}): {d.free/1024**3:.1f} GB free / "
            f"{d.total/1024**3:.1f} GB total"
        )
    except Exception as e:
        out.append(f"Disk: unavailable ({type(e).__name__})")

    # ---------- Python ----------
    pkgs = []
    for p in ("ollama", "pydantic", "colorama", "psutil"):
        try:
            from importlib.metadata import version
            pkgs.append(f"{p}={version(p)}")
        except Exception:
            pkgs.append(f"{p}=missing")
    out.append(
        f"=== PYTHON ===\n"
        f"Exe: {sys.executable}\n"
        f"Version: {sys.version.splitlines()[0]}\n"
        f"Venv: {os.environ.get('VIRTUAL_ENV') or 'none'}\n"
        f"Packages: {', '.join(pkgs)}"
    )

    # ---------- Ollama ----------
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=1.5) as r:
            tags = json.loads(r.read().decode())
        installed = [
            f"{m.get('name')}({m.get('size',0)/1024**3:.1f}GB)"
            for m in tags.get("models", [])
        ]
        with urllib.request.urlopen("http://localhost:11434/api/ps", timeout=1.5) as r:
            ps = json.loads(r.read().decode())
        loaded = [m.get("name") for m in ps.get("models", [])]
        out.append(
            f"=== OLLAMA ===\n"
            f"Status: running\n"
            f"Installed ({len(installed)}): {', '.join(installed) or 'none'}\n"
            f"Loaded: {', '.join(loaded) or 'none'}"
        )
    except Exception as e:
        out.append(f"=== OLLAMA ===\nStatus: unreachable ({type(e).__name__})")

    # ---------- Git ----------
    if (cwd / ".git").exists():
        git_lines = []
        for cmd in (["git", "branch", "--show-current"],
                    ["git", "status", "-sb"],
                    ["git", "log", "-1", "--oneline"]):
            try:
                r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                                   timeout=2.0, encoding="utf-8", errors="replace")
                git_lines.append((r.stdout or "").strip().splitlines()[0] if r.stdout else "")
            except Exception:
                pass
        out.append("=== GIT ===\n" + "\n".join(l for l in git_lines if l))

    # ---------- Directory tree ----------
    tree, count = [], 0
    try:
        for dirpath, dirnames, filenames in os.walk(cwd):
            p = Path(dirpath)
            depth = len(p.relative_to(cwd).parts)
            if depth > 2:
                dirnames[:] = []
                continue
            dirnames[:] = sorted(
                d for d in dirnames
                if not d.startswith(".") and d not in ("__pycache__", "node_modules", ".venv", "venv")
            )
            prefix = "  " * depth
            rel = p.relative_to(cwd)
            tree.append(f"{prefix}{rel}{os.sep}")
            for f in sorted(filenames)[:8]:
                if count >= 50:
                    break
                tree.append(f"{prefix}  {f}")
                count += 1
            if count >= 50:
                tree.append(f"{prefix}... (truncated)")
                break
        out.append(f"=== TREE ({cwd}) ===\n" + "\n".join(tree))
    except Exception as e:
        out.append(f"=== TREE ===\nunavailable ({type(e).__name__})")

    # ---------- Redacted environment ----------
    sensitive = ("KEY", "TOKEN", "SECRET", "PASS", "PWD", "AUTH", "COOKIE", "PRIVATE", "CRED")
    useful = ("PATH", "USERNAME", "USERPROFILE", "HOMEPATH", "TEMP", "TMP",
              "VIRTUAL_ENV", "OLLAMA_HOST", "OLLAMA_MODELS", "CUDA_VISIBLE_DEVICES",
              "LANG", "SHELL", "TERM", "COMPUTERNAME")
    env_lines = []
    for k in useful:
        if k in os.environ:
            v = os.environ[k]
            if any(s in k.upper() for s in sensitive):
                v = "[REDACTED]"
            env_lines.append(f"{k}={v[:160]}")
    out.append("=== ENV (selected, redacted) ===\n" + ("\n".join(env_lines) or "(none)"))

    result = "\n\n".join(out)
    if len(result) > MAX_CHARS:
        result = result[:MAX_CHARS] + "\n\n[TRUNCATED — output exceeded 6000 chars]"

    Path(BASE_DIR / "agent" / "machine.soul").write_text(result, encoding="utf-8")
