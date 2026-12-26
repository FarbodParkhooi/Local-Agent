import csv
import operator
import re
import pymupdf, os, json
from pathlib import Path

DEFAULT_MAX_CHARS = 4500


def _json_query_parts(query: str) -> list[str | int]:
    """Convert a dotted JSON query such as ``users[0].name`` to path parts."""
    parts: list[str | int] = []
    pattern = re.compile(r"[^.\[\]]+|\[(\d+|[^\]]+)\]")
    for match in pattern.finditer(query.strip()):
        value = match.group(1) or match.group(0)
        value = value.strip("[]")
        if value.isdigit():
            parts.append(int(value))
        else:
            parts.append(value.strip("'\""))
    return parts


def read_json(path: str | Path, query: str = "", max_chars: int = DEFAULT_MAX_CHARS) -> str:
    """Read a JSON file and optionally return one nested value.

    Use dotted paths with zero-based list indexes for ``query``, for example
    ``users[0].name`` or ``settings.theme``. Leave ``query`` empty to return
    the complete document. Output is capped at ``max_chars``.

    Args:
        path: Path to the JSON file. DO NOT insert a directory path without a filename.
        query: Optional dotted path into the JSON data, such as ``users[0].name``.
        max_chars: Maximum number of characters to return (default 4500).

    Returns:
        The complete JSON document or the value selected by ``query``.
    """
    file_path = Path(path)
    if not file_path.is_file():
        return f"ERROR: not a file: {path}"
    try:
        with file_path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        return f"ERROR: invalid JSON in {path}: {exc}"
    except UnicodeDecodeError:
        return f"ERROR: cannot decode JSON file as UTF-8: {path}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    if query and query.strip():
        current = data
        try:
            for part in _json_query_parts(query):
                if isinstance(part, int):
                    current = current[part]
                else:
                    current = current[part]
        except (KeyError, IndexError, TypeError):
            return f"ERROR: query path not found: {query}"
        data = current

    output = json.dumps(data, ensure_ascii=False, indent=2, default=str)
    if len(output) > max_chars:
        return output[:max_chars] + f"\n[TRUNCATED: shown {max_chars} of {len(output)} chars]"
    return output


def _csv_value(value: str):
    """Coerce common CSV scalar values for useful filter comparisons."""
    text = value.strip()
    if text.lower() in {"true", "false"}:
        return text.lower() == "true"
    if text.lower() in {"null", "none"}:
        return None
    try:
        return float(text) if "." in text else int(text)
    except ValueError:
        return text


def _csv_matches(row: dict[str, str], expression: str) -> bool:
    """Evaluate one simple CSV filter: column=value, !=, >, >=, <, <=, contains."""
    match = re.fullmatch(r"\s*([\w .-]+?)\s*(contains|==|!=|>=|<=|=|>|<)\s*(.*?)\s*", expression)
    if not match:
        raise ValueError("filter must look like column=value, column!=value, or column contains value")
    column, operation, expected_text = match.groups()
    if column not in row:
        raise KeyError(column)
    actual_text = row.get(column, "")
    expected = _csv_value(expected_text.strip("'\""))
    actual = _csv_value(actual_text)
    if operation == "contains":
        return expected_text.strip("'\"").lower() in actual_text.lower()
    if operation == "=":
        operation = "=="
    comparisons = {"==": operator.eq, "!=": operator.ne, ">": operator.gt,
                   ">=": operator.ge, "<": operator.lt, "<=": operator.le}
    try:
        return comparisons[operation](actual, expected)
    except TypeError:
        return comparisons[operation](actual_text, str(expected))


def read_csv(path: str | Path, columns: list[str] | str | None = None,
             filter: str = "", max_rows: int = 100, max_chars: int = DEFAULT_MAX_CHARS) -> str:
    """Read a CSV file as JSON records, optionally selecting and filtering rows.

    ``columns`` may be a list or a comma-separated string. ``filter`` supports
    one expression such as ``status=active``, ``age>=18``, or ``name contains ali``.

    Args:
        path: Path to the CSV file. DO NOT insert a directory path without a filename.
        columns: Column names to return, as a list or comma-separated string. None returns all columns.
        filter: One simple row filter, such as ``status=active`` or ``age>=18``.
        max_rows: Maximum number of matching rows to return (default 100).
        max_chars: Maximum number of characters to return (default 4500).

    Returns:
        Matching CSV rows formatted as JSON records.
    """
    file_path = Path(path)
    if not file_path.is_file():
        return f"ERROR: not a file: {path}"
    try:
        with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                return "ERROR: CSV has no header row"
            selected = columns
            if isinstance(selected, str):
                selected = [item.strip() for item in selected.split(",") if item.strip()]
            if selected:
                missing = [name for name in selected if name not in reader.fieldnames]
                if missing:
                    return f"ERROR: columns not found: {', '.join(missing)}"

            rows = []
            for row in reader:
                if filter:
                    try:
                        if not _csv_matches(row, filter):
                            continue
                    except KeyError as exc:
                        return f"ERROR: filter column not found: {exc.args[0]}"
                    except ValueError as exc:
                        return f"ERROR: invalid CSV filter: {exc}"
                rows.append({name: row.get(name, "") for name in selected} if selected
                            else dict(row))
                if len(rows) >= max_rows:
                    break
    except UnicodeDecodeError:
        return f"ERROR: cannot decode CSV file as UTF-8: {path}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    output = json.dumps(rows, ensure_ascii=False, indent=2)
    if len(output) > max_chars:
        output = output[:max_chars] + f"\n[TRUNCATED: shown {max_chars} chars]"
    if len(rows) >= max_rows:
        output += f"\n[NOTE: output capped at {max_rows} rows]"
    return output

def read_file(file_address: str | Path, max_chars: int = DEFAULT_MAX_CHARS) -> str:
    """Read a text file (or the beginning of a large one).

    IMPORTANT: read_file inserts up to 4500 chars into context (~1100 tokens).
    Use read_file_smart instead for any question about the file's contents —
    only call read_file when you need the raw text (edit, verbatim copy,
    or the user asked to see the file).

    For large files the output is truncated at `max_chars` with a marker
    explaining how to read more. Use `search_file` to locate content or
    `read_lines` to page through the file.

    Args:
        file_address: Path to the file. DO NOT insert directory path, just real file addresses.
        max_chars: Maximum characters to return (default 4500).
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

def read_lines(file_address: str | Path, start_line: int = 1, end_line: int = 200,
               max_total_chars: int = 2500) -> str:
    """Read a specific range of lines from a text file.

    Use this to page through a file after read_file reports a truncation.
    Each line is returned prefixed with its line number so you can follow up
    with a narrower range if the output is truncated.

    Args:
        file_address: Path to the file. DO NOT insert directory path, just real file addresses.
        start_line: First line to read (1-indexed, inclusive).
        end_line: Last line to read (1-indexed, inclusive).
        max_total_chars: Maximum total characters to return (default 2500).
    """
    p = Path(file_address)
    if p.is_dir():
        return (f"ERROR: '{file_address}' is a directory, not a file. "
                f"read_lines reads INSIDE ONE FILE. "
                f"Use list_dir({str(p)!r}) to see files, "
                f"or search_dir({str(p)!r}) to find files by name.")
    if not p.is_file():
        return f"ERROR: file not found: {file_address}"

    try:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    except FileNotFoundError:
        return f"ERROR: file not found: {file_address}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    total = len(lines)
    start = max(1, int(start_line)) - 1
    end = min(total, int(end_line))
    if start >= total:
        return f"ERROR: start_line {start_line} is past end of file ({total} lines)"

    header = f"[lines {start + 1}-{end} of {total}]\n"
    out = header
    for i in range(start, end):
        part = f"{i + 1}: {lines[i]}\n"
        if len(out) + len(part) > max_total_chars:
            out += f"[... truncated — lines {i + 1}-{end} not shown. "
            out += f"Call read_lines with a smaller range starting at {i + 1}.]\n"
            break
        out += part
    return out.rstrip()

def search_file(file_address: str | Path, query: str, max_matches: int = 50,
                context_lines: int = 0, max_line_chars: int = 1200) -> str:
    """Search a file for a substring (case-insensitive), returning line numbers.

    Use this to find specific content in a large file without reading all of it.
    Each matching line is shown up to max_line_chars; if a line is longer, a
    suffix shows how many more characters are on it (use read_lines to see
    the rest).

    Args:
        file_address: Path to the file. DO NOT insert directory path, just real file addresses.
        query: Substring to search for (case-insensitive).
        max_matches: Maximum matches to return (default 50).
        context_lines: Extra lines to show before and after each match.
        max_line_chars: Maximum characters to show per line (default 1200).
    """
    p = Path(file_address)
    if p.is_dir():
        return (f"ERROR: '{file_address}' is a directory, not a file. "
                f"search_file searches INSIDE ONE FILE. "
                f"Use list_dir({str(p)!r}) to see files, "
                f"or search_dir({str(p)!r}, {query!r}) to find files by name.")
    if not p.is_file():
        return f"ERROR: not a file: {file_address}"
    try:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    q = query.lower()
    hits = [i for i, line in enumerate(lines) if q in line.lower()]
    if not hits:
        return f"no matches for {query!r} in {len(lines)} lines"

    def fmt(idx: int) -> str:
        line = lines[idx]
        shown = line[:max_line_chars]
        if len(line) > max_line_chars:
            shown += f" ...({len(line) - max_line_chars} more chars)"
        return shown

    out_parts = []
    for i in hits[:max_matches]:
        lo = max(0, i - context_lines)
        hi = min(len(lines), i + context_lines + 1)
        for j in range(lo, hi):
            marker = "→" if j == i else " "
            out_parts.append(f"{marker} {j + 1}: {fmt(j)}")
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

def read_pdf(file_address: str | Path, start_page: int = 1, end_page: int | None = None,
             max_chars: int = 4500) -> str:
    """Read a PDF and return its plain text.

    Use this for PDF files. For large PDFs, use start_page/end_page to page
    through (1-indexed). Output is capped at max_chars with a truncation
    marker showing which page it stopped at.

    Args:
        file_address: Path to the PDF file.
        start_page: First page to read (1-indexed, default 1).
        end_page: Last page to read (1-indexed, inclusive). None = all remaining pages.
        max_chars: Maximum characters to return (default 4500).
    """
    try:
        file = pymupdf.open(file_address)
    except FileNotFoundError:
        return f"ERROR: file not found: {file_address}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    total_pages = len(file)
    start = max(1, int(start_page)) - 1
    end = total_pages if end_page is None else min(total_pages, int(end_page))

    if start >= total_pages:
        file.close()
        return f"ERROR: start_page {start_page} is past end (total {total_pages} pages)"

    result = f"PDF_READER_TOOL: pages {start + 1}-{end} of {total_pages}\n"
    used = len(result)
    try:
        for page_num in range(start, end):
            page = file[page_num]
            block = f"PDF_READER_TOOL: Page {page_num + 1}\n{page.get_text()}\n"
            if used + len(block) > max_chars:
                result += (f"\n[TRUNCATED at page {page_num + 1}. "
                           f"Call read_pdf({str(file_address)!r}, start_page={page_num + 1}) "
                           f"to continue.]")
                break
            result += block
            used += len(block)
    finally:
        file.close()
    return result

def search_dir(dir_address: str | Path, query: str = "", max_matches: int = 50,
               max_depth: int = 4) -> str:
    """Recursively search a directory tree for files whose name matches query.

    Use this when the user does not know a filename or asks to search across
    folders. If query is empty, returns a recursive listing of files.

    Hidden directories (starting with .) and common noise directories
    (.git, node_modules, __pycache__, .venv, etc.) are skipped.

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
    noise = ("__pycache__", "node_modules", ".venv", "venv")

    for dirpath, dirnames, filenames in os.walk(root):
        depth = len(Path(dirpath).relative_to(root).parts)
        if depth > max_depth:
            dirnames[:] = []
            continue
        dirnames[:] = [
            d for d in dirnames
            if not d.startswith(".") and d not in noise
        ]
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

def get_machine_data() -> str:
    """Return the user's machine information snapshot.

    Includes: OS, CPU, RAM, GPU, disk space, working directory, installed
    Ollama models, loaded models, Git status, directory tree, and env vars.

    Call this when the user asks about their system, hardware, GPU, disk,
    installed Ollama models, or where files are located. Do NOT guess
    hardware specs — always fetch with this tool first.

    Returns fresh data from startup; results reflect the state when the
    agent started, not current live state.
    """
    try:
        from utilities.general_information import General_information as gi
        return gi.MACHINE_DATA.read_text(encoding="utf-8")
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

def recall_summary(N: int = 3) -> str:
    """Recall summaries of the last N previous sessions.

    Each previous session's summary describes what happened in that session:
    what the user asked, what was done, files touched, unresolved items, and
    user preferences.

    Use this when the user asks about something from a previous session
    ("last time", "earlier", "we discussed", "what were we talking about"),
    or when you need context from before the current session started.

    Do NOT use this for the current session — the current conversation is
    already in your message history.

    Args:
        N: Number of previous session summaries to return (default 3).
           Returns the N most recent sessions, newest first.
    """
    from utilities.general_information import General_information as gi
    files = sorted(gi.SUMMARIZER_HISTORY_DIR.glob("*.json"))[-N:]
    out = []

    for i, f in enumerate(reversed(files)):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))

            if i == 0:
                tag = "LAST CONVERSATION"
            elif i == 1:
                tag = "PREVIOUS CONVERSATION"
            else:
                tag = f"{i + 1} CONVERSATIONS AGO"

            out.append(
                f"=== {tag} ===\n"
                f"{json.dumps(data, indent=2, ensure_ascii=False)}"
            )

        except Exception:
            pass

    return "\n\n".join(out)

def _ask_model(messages, model, options, keep_alive, think=False) -> str:
    from utilities.general_information import General_information as gi
    try:
        resp = gi.CLIENT.chat(
            messages=messages, model=model, options=options,
            keep_alive=keep_alive, think=think,
        )
    except Exception as exc:
        return f"ERROR: LLM call failed — {type(exc).__name__}: {exc}"
    content = (resp.message.content or "").strip()
    if not content and resp.message.thinking:
        return resp.message.thinking.strip() 
    return content

def read_file_smart(file_address: str | Path, wanted_info: str, think: bool=False) -> str:
    """Read a text file and let a LLM extract only the information you ask for.

    Use this when you need to find specific information in a medium-sized(or bigger size on think=True) file
    (up to ~10000 chars on think=False and ~18000 on think=True) without pulling the whole file into your context.
    Much cheaper than read_file for files you only want a summary of.

    Args:
        file_address: Path to the file. DO NOT insert directory path, just real file addresses.
        wanted_info: What you want from the file (a question or description of the info to extract).
        think: If you set this to True, it will use a much heavyer model and has two results:
            (a) You can read much bigger files
            (b) You can do more processes and get longer responses

    Returns:
        The LLM's answer to wanted_info, or ERROR if something failed.
    """
    from utilities.general_information import General_information as gi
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

    if think:
        total = len(text)
        truncated = False
        if total > 18000:
            text = text[:18000]
            truncated = True

        messages = [ 
            {"role": "system", "content": gi.SMART_FILE_READER_SOUL.read_text(encoding="utf-8")},
            {"role": "user", "content": f"REQUESTED_INFO: {wanted_info}\n\nFILE_DATA:\n{text}"},
        ]
        answer = (_ask_model(messages, gi.AGENT_OLLAMA_MODEL[0], gi.AGENT_OLLAMA_MODEL[3], gi.AGENT_OLLAMA_MODEL[4], True) or "").strip()
        
        if not answer:
            return "ERROR: LLM returned empty response"
        if truncated:
            return (f"[NOTE: file was {total} chars; only first 18000 chars were shown to the LLM. "
                    f"Use search_file/read_lines for anything beyond that.]\n\n{answer}")
        
        return answer
    else:
        total = len(text)
        truncated = False
        if total > 10000:
            text = text[:10000]
            truncated = True
    
        messages = [
            {"role": "system", "content": gi.SMART_FILE_READER_SOUL.read_text(encoding="utf-8")},
            {
                "role": "user",
                "content": (
                    f"REQUESTED_INFO: {wanted_info}\n\n"
                    f"FILE_DATA:\n{text}"
                ),
            },
        ]

        llm_resp = _ask_model(messages, gi.TRANSLATOR_OLLAMA_MODEL[0], gi.TRANSLATOR_OLLAMA_MODEL[2], gi.TRANSLATOR_OLLAMA_MODEL[3])

        answer = (llm_resp or "").strip()
        if not answer:  return "ERROR: LLM returned empty response"

        if truncated:
            return (
                f"[NOTE: file was {total} chars; only first 10000 chars were shown to the LLM. "
                f"Use search_file/read_lines for anything beyond that.]\n\n"
                f"{answer}"
            )
        
        return answer

def grep_files(dir_address: str | Path, pattern: str, file_glob: str = "*",
               max_matches: int = 50, max_line_chars: int = 1200,
               context_lines: int = 0, max_depth: int = 4,
               max_files: int = 5000) -> str:
    """Search file CONTENTS across a directory tree for a substring (case-insensitive).

    Scans EVERY file including hidden/noise dirs (.git, node_modules, __pycache__,
    .venv) — slow on large trees, so pass a file_glob like "*.py" whenever possible.

    Args:
        dir_address: Root directory to search.
        pattern: Substring to find in file contents (case-insensitive).
        file_glob: Filename filter (default "*" = all files). Use "*.py", "*.txt", etc. to speed up.
        max_matches: Maximum matching lines to return (default 50).
        max_line_chars: Max chars per line (default 1200).
        context_lines: Extra lines before/after each match (default 0).
        max_depth: Maximum recursion depth (default 4).
        max_files: Hard cap on files scanned to prevent runaway timeouts (default 5000).

    Returns:
        Matching lines formatted as "<filepath>:<lineno>: <text>", or "no matches".
    """
    import fnmatch

    skip_ext = (".pyc", ".pyo", ".so", ".dll", ".exe", ".bin", ".png", ".jpg",
                ".jpeg", ".gif", ".zip", ".tar", ".gz", ".7z", ".pdf", ".mp4",
                ".mp3", ".wav", ".ico", ".woff", ".woff2", ".ttf")

    try:
        root = Path(dir_address)
        if not root.is_dir():
            return f"ERROR: not a directory: {dir_address}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

    q = pattern.lower()
    hits: list[str] = []
    files_scanned = 0

    for dirpath, dirnames, filenames in os.walk(root):
        depth = len(Path(dirpath).relative_to(root).parts)
        if depth > max_depth:
            dirnames[:] = []
            continue
        # No dir filter — everything is searched

        for fname in filenames:
            if not fnmatch.fnmatch(fname, file_glob):
                continue
            if fname.lower().endswith(skip_ext):
                continue
            fpath = Path(dirpath) / fname
            try:
                lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
            except Exception:
                continue
            files_scanned += 1

            for i, line in enumerate(lines):
                if q in line.lower():
                    lo = max(0, i - context_lines)
                    hi = min(len(lines), i + context_lines + 1)
                    for j in range(lo, hi):
                        shown = lines[j][:max_line_chars]
                        if len(lines[j]) > max_line_chars:
                            shown += f" ...({len(lines[j]) - max_line_chars} more chars)"
                        marker = "→" if j == i else " "
                        hits.append(f"{fpath}:{j + 1}:{marker} {shown}")
                    if context_lines:
                        hits.append("")
                    if len(hits) >= max_matches:
                        break
            if len(hits) >= max_matches or files_scanned >= max_files:
                break
        if len(hits) >= max_matches or files_scanned >= max_files:
            break

    if not hits:
        extra = f" (stopped after {files_scanned} files)" if files_scanned >= max_files else ""
        return f"no matches for {pattern!r} in {files_scanned} files under {root}{extra}"
    out = "\n".join(hits).rstrip()
    if len(hits) >= max_matches:
        out += f"\n... (capped at {max_matches} matches across {files_scanned} files)"
    return out
