from subprocess import run as _run, TimeoutExpired

def terminal(command: str) -> str:
    """Run an operating-system command and return its output.

    Use this only when the user explicitly asks to run a shell/terminal
    command. Do not use it for ordinary conversation or dedicated file tools.
    """
    if not command or not command.strip():
        return "ERROR: command is empty"
    try:
        result = _run(command, shell=True, capture_output=True, text=True, timeout=30)
        output = ((result.stdout or "") + (result.stderr or "")).strip()
        if result.returncode != 0:
            return f"ERROR: command exited with status {result.returncode}\n{output}".rstrip()
        return output or "OK: command completed with no output"
    except TimeoutExpired:
        return "ERROR: command timed out after 30 seconds"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"
