from pathlib import Path
import pymupdf, os

DEFAULT_MAX_CHARS = 8000

def read_file(file_address: str | Path, max_chars: int = DEFAULT_MAX_CHARS) -> str:
    """Read a text file (or the beginning of a large one).

    For large files the output is truncated at `max_chars` with a marker
    explaining how to read more. Use `search_file` to locate content or
    `read_lines` to page through the file.

    Args:
        file_address: Path to the file. DO NOT insert directory path, just real file addresses.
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

def read_lines(file_address: str | Path, start_line: int = 1, end_line: int = 200,) -> str:
    """Read a specific range of lines from a text file.

    Use this to page through a file after read_file reports a truncation.

    Args:
        file_address: Path to the file. DO NOT insert directory path, just real file addresses.
        start_line: First line to read (1-indexed, inclusive).
        end_line: Last line to read (1-indexed, inclusive).
    """
    try:
        lines = Path(file_address).read_text(encoding="utf-8", errors="replace").splitlines()
    except FileNotFoundError:
        return f"ERROR: file not found: {file_address}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    total = len(lines)
    start = max(1, int(start_line)) - 1
    end = min(total, int(end_line))
    if start >= total:
        return f"ERROR: start_line {start_line} is past end of file ({total} lines)"

    chunk = lines[start:end]
    return f"[lines {start + 1}-{end} of {total}]\n" + "\n".join(chunk)

def search_file(file_address: str | Path, query: str, max_matches: int = 50, context_lines: int = 0) -> str:
    """Search a file for a substring (case-insensitive), returning line numbers.

    Use this to find specific content in a large file without reading all of it.

    Args:
        file_address: Path to the file. DO NOT insert directory path, just real file addresses.
        query: Substring to search for (case-insensitive).
        max_matches: Maximum matches to return (default 50).
        context_lines: Extra lines to show before and after each match.
    """
    try:
        lines = Path(file_address).read_text(encoding="utf-8", errors="replace").splitlines()
    except FileNotFoundError:
        return f"ERROR: file not found: {file_address}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    q = query.lower()
    hits = [i for i, line in enumerate(lines) if q in line.lower()]
    if not hits:
        return f"no matches for {query!r} in {len(lines)} lines"

    out_parts = []
    for i in hits[:max_matches]:
        lo = max(0, i - context_lines)
        hi = min(len(lines), i + context_lines + 1)
        for j in range(lo, hi):
            marker = "→" if j == i else " "
            out_parts.append(f"{marker} {j + 1}: {lines[j][:300]}")
        if context_lines:
            out_parts.append("")

    out = "\n".join(out_parts).rstrip()
    if len(hits) > max_matches:
        out += f"\n\n... and {len(hits) - max_matches} more matches"
    return out

def file_info(file_address: str | Path) -> str:
    """Return metadata about a file: size, line count, and a preview of the beginning.

    Use this before read_file on an unknown file to decide how to read it.

    Args:
        file_address: Path to the file. DO NOT insert directory path, just real file addresses.
    """
    try:
        path = Path(file_address)
        if not path.is_file():
            return f"ERROR: not a file: {file_address}"
        stat = path.stat()
        text = path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return f"ERROR: file not found: {file_address}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    lines = text.splitlines()
    preview_n = min(5, len(lines))
    preview = "\n".join(f"  {i + 1}: {lines[i][:150]}" for i in range(preview_n))

    return (
        f"path: {path}\n"
        f"size: {stat.st_size} bytes\n"
        f"lines: {len(lines)}\n"
        f"first {preview_n} lines:\n{preview}"
    )

def list_dir(dir_address: str|Path) -> str:
    """Returns a list from every filename in a directory

    Use this to search in a directory for a file if you were not sure about the filename.
    
    Args:
        dir_address: Path to the directory, DO NOT insert file name, just directory path
    """
    try:
        path = Path(dir_address)
        if path.is_dir():
            return "\n".join(os.listdir(dir_address)) 
        else: 
            return "Path was not a directory"
    except Exception as exc:
        return f"Unknown error: {exc}"

def read_pdf(file_address: str | Path, max_chars: int = 8000) -> str:
    try:
        file = pymupdf.open(file_address)
    except FileNotFoundError:
        return f"ERROR: file not found: {file_address}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    result = f"PDF_READER_TOOL: total pages={len(file)}\n"
    used = len(result)
    try:
        for page in file:
            block = f"PDF_READER_TOOL: Page {page.number + 1}\n{page.get_text()}\n"
            if used + len(block) > max_chars:
                result += f"\n[TRUNCATED at page {page.number + 1} of {len(file)} — use a page-specific PDF tool or read_pdf_pages]"
                break
            result += block
            used += len(block)
    finally:
        file.close()
    return result

def search_dir(dir_address: str | Path, query: str = "", max_matches: int = 50, max_depth: int = 4) -> str:
    """Recursively search a directory tree for files whose name matches query.

    Use this when the user does not know a filename or asks to search across
    folders. If query is empty, returns a recursive listing of files.

    Args:
        dir_address: Root directory to search.
        query: Substring to match in filenames (case-insensitive). Empty = list all.
        max_matches: Maximum matches to return.
        max_depth: Maximum recursion depth.
    """
    try:
        root = Path(dir_address)
        if not root.is_dir():
            return f"ERROR: not a directory: {dir_address}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    q = query.lower()
    hits: list[str] = []

    for dirpath, dirnames, filenames in os.walk(root):
        depth = len(Path(dirpath).relative_to(root).parts)
        if depth > max_depth:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames]
        for fname in filenames:
            if not q or q in fname.lower():
                hits.append(str(Path(dirpath) / fname))
                if len(hits) >= max_matches:
                    break
        if len(hits) >= max_matches:
            break

    if not hits:
        return f"no matches for {query!r} in {root}"
    out = "\n".join(hits)
    if len(hits) >= max_matches:
        out += f"\n... (capped at {max_matches} matches)"
    return out
