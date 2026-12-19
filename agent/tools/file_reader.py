from pathlib import Path

DEFAULT_MAX_CHARS = 8000

def read_file(file_address: str | Path, max_chars: int = DEFAULT_MAX_CHARS) -> str:
    """Read a text file (or the beginning of a large one).

    For large files the output is truncated at `max_chars` with a marker
    explaining how to read more. Use `search_file` to locate content or
    `read_lines` to page through the file.

    Args:
        file_address: Path to the file.
        max_chars: Maximum characters to return (default 8000).
    """
    try:
        path = Path(file_address)
        if not path.is_file():
            return f"ERROR: not a file: {file_address}"
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return f"ERROR: file not found: {file_address}"
    except UnicodeDecodeError:
        try:
            text = Path(file_address).read_text(encoding="latin-1")
        except Exception as exc:
            return f"ERROR: cannot decode {file_address}: {exc}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    total = len(text)
    if total <= max_chars:
        return text

    line_count = text.count("\n") + 1
    return (
        text[:max_chars]
        + f"\n\n[TRUNCATED: shown {max_chars} of {total} chars "
        + f"(~{line_count} lines). Use search_file({file_address!r}, query) "
        + f"to find content, or read_lines({file_address!r}, start_line, end_line) "
        + f"to page through.]"
    )