from pathlib import Path
import shutil

def write_file(file_address:str|Path, data:str) -> str:
    """Using this tool you can write on files.

    If file doesn't exists, it would create the file
    And if file exists, it will overwrite it. 
    BE CAREFUL: if file exists and this tool be used, the file data will be replaced completely by new data.

    Args:
        file_address: Path to the file. DO NOT insert directory path, just real file addresses.
        data: the data you would like to write in the file
    """
    try:
        file = Path(file_address)

        file.write_text(data, encoding="utf-8")

        return "File saved successfully."

    except Exception as exc:
        return f"FILE_WRITER_FAILED: {exc}"

def delete_file_or_dir(file_address: str | Path, recursive: bool = False) -> str:
    """Delete a file or directory.

    For directories, the directory must be empty unless recursive=True.
    Call file_info() first to confirm what you're about to delete — there
    is no undo.

    Args:
        file_address: Path to the file or directory to delete.
        recursive: If True, delete directories and their contents (default False).

    Returns:
        "OK: deleted <path>" on success.
    """
    try:
        path = Path(file_address)
        if not path.exists():
            return f"ERROR: not found: {file_address}"
        if path.is_dir():
            if recursive:
                shutil.rmtree(path)
            else:
                path.rmdir()   # raises OSError if non-empty — intentional
        else:
            path.unlink()
        return f"OK: deleted {path}"
    except OSError as exc:
        return (f"ERROR: {type(exc).__name__}: {exc} "
                f"(directory may not be empty — pass recursive=True to delete recursively)")
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"


def create_dir(dir_address: str | Path) -> str:
    """Create a directory (and any missing parent directories).

    Args:
        dir_address: Path to the directory.

    Returns:
        "OK: created <path>" or "OK: <path> already exists".
    """
    try:
        path = Path(dir_address)
        if path.exists():
            return f"OK: {path} already exists"
        path.mkdir(parents=True, exist_ok=True)
        return f"OK: created {path}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

def move_file(src: str | Path, dst: str | Path) -> str:
    """Move or rename a file or directory.

    Use this to rename a file in-place (same dir, different name) or move it
    to a different location. Works for both files and directories.

    Args:
        src: Source path (must exist).
        dst: Destination path. If dst is an existing directory, src is moved
             into it. Otherwise dst is the new path — renames if in the same
             directory.

    Returns:
        "OK: moved <src> -> <dst>" or "OK: renamed <src> -> <dst>".
    """
    try:
        src_p = Path(src)
        dst_p = Path(dst)
        if not src_p.exists():
            return f"ERROR: not found: {src}"
        dst_p.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src_p), str(dst_p))
        action = "renamed" if src_p.parent == dst_p.parent else "moved"
        return f"OK: {action} {src_p} -> {dst_p}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"
