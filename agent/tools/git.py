from pathlib import Path
from subprocess import run as _run, TimeoutExpired


def _git_command(cwd: str | Path, args: list[str], timeout: int = 30) -> str:
    """Run a Git command in ``cwd`` and return its output or an error."""
    workdir = Path(cwd)
    if not workdir.is_dir():
        return f"ERROR: not a directory: {cwd}"
    try:
        result = _run(
            ["git", "-C", str(workdir), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except TimeoutExpired:
        return f"ERROR: git command timed out after {timeout} seconds"
    except FileNotFoundError:
        return "ERROR: git executable was not found"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    output = ((result.stdout or "") + (result.stderr or "")).strip()
    if result.returncode != 0:
        return f"ERROR: git exited with status {result.returncode}\n{output}".rstrip()
    return output or "OK: git command completed with no output"


def git_status(cwd: str | Path = ".") -> str:
    """Return the current Git branch and working-tree status.

    Args:
        cwd: Repository directory. Defaults to the current directory.

    Returns:
        Current branch information followed by short working-tree changes.
    """
    branch = _git_command(cwd, ["branch", "--show-current"])
    status = _git_command(cwd, ["status", "--short"])
    if branch.startswith("ERROR:"):
        return branch
    if status.startswith("ERROR:"):
        return status
    return f"branch: {branch}\nworking tree:\n{status}"


def git_diff(cwd: str | Path = ".", path: str | Path | None = None,
             staged: bool = False, max_chars: int = 12000) -> str:
    """Return a Git diff for the working tree or index.

    Args:
        cwd: Repository directory. Defaults to the current directory.
        path: Optional file or directory path to limit the diff.
        staged: Show staged changes instead of unstaged changes when True.
        max_chars: Maximum number of diff characters to return (default 12000).

    Returns:
        A unified Git diff, with a truncation marker when it exceeds ``max_chars``.
    """
    args = ["diff"]
    if staged:
        args.append("--cached")
    if path is not None:
        args.extend(["--", str(path)])
    output = _git_command(cwd, args)
    if output.startswith("ERROR:") or len(output) <= max_chars:
        return output
    return output[:max_chars] + f"\n[TRUNCATED: shown {max_chars} of {len(output)} chars]"


def git_log(cwd: str | Path = ".", limit: int = 10,
            path: str | Path | None = None) -> str:
    """Return recent Git commits in a compact format.

    Args:
        cwd: Repository directory. Defaults to the current directory.
        limit: Maximum number of commits to return (default 10).
        path: Optional file or directory path to limit the history.

    Returns:
        Recent commits showing hash, author, date, and subject.
    """
    try:
        count = max(1, min(int(limit), 100))
    except (TypeError, ValueError):
        return "ERROR: limit must be an integer"
    args = ["log", f"-{count}", "--date=iso", "--pretty=format:%h | %an | %ad | %s"]
    if path is not None:
        args.extend(["--", str(path)])
    return _git_command(cwd, args)


def git_restore(path: str | Path, cwd: str | Path = ".", staged: bool = False) -> str:
    """Restore a tracked file from Git and discard its selected changes.

    This operation can permanently discard uncommitted work. Use it only when
    the user explicitly asks to restore the specified path.

    Args:
        path: File or directory path to restore. This argument is required.
        cwd: Repository directory. Defaults to the current directory.
        staged: Restore the index instead of the working tree when True.

    Returns:
        Git's result after restoring the requested path, or an error message.
    """
    if not str(path).strip():
        return "ERROR: path is required"
    args = ["restore"]
    if staged:
        args.append("--staged")
    args.extend(["--", str(path)])
    return _git_command(cwd, args)
