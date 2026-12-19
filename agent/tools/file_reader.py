from pathlib import Path

def read_file(file_address: str | Path) -> str:
    """Read a text file and return its contents.

    Args:
        file_address: Path to the file to read.
    """
    try:
        text = Path(file_address).read_text(encoding="utf-8")
    except FileNotFoundError:
        return f"ERROR: file not found: {file_address}"
    except UnicodeDecodeError:
        try:
            text = Path(file_address).read_text(encoding="latin-1")
        except Exception as exc:
            return f"ERROR: cannot decode {file_address}: {exc}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    return text