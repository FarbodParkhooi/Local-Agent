from urllib.parse import urlparse
from bs4 import BeautifulSoup
from ddgs import DDGS
import json
import requests
from pathlib import Path

def search_web_text(query: str, region: str = "us-en", timelimit: str | None = None, max_results: int | None = 10, page: int = 1, block_desc: bool = False):
    """Search the internet for relevant webpages.

    Args:
        query: Search query.
        region: Search region, e.g. us-en, uk-en.
        timelimit: d, w, m, y.
        max_results: Maximum number of results.
        page: Results page.
        block_desc: Exclude descriptions if True.

    Returns:
        Formatted search results.
    """

    try:
        results = DDGS().text(
            query=query,
            max_results=max_results,
            region=region,
            timelimit=timelimit,
            page=page,
            safesearch="moderate"
        )

        output = ""

        if not results:
            return "ERROR: Nothing has been found."

        for idx, result in enumerate(results, start=1):

            title = result.get("title", "No title")
            url = result.get("href", "No URL")

            output += (
                f"[{idx}] Title: {title} "
                f"(URL: {url})\n"
            )

            if not block_desc:
                description = result.get(
                    "body", "No description"
                )

                output += f"Description: {description}\n"

            output += "\n"

        return output

    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"

def read_webpage(url: str) -> str:
    """Extract readable text from a webpage.

    Args:
        url: URL of the webpage.

    Returns:
        Extracted webpage text.
    """

    try:
        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):
            return "Invalid URL scheme."

        if not parsed.hostname:
            return "Invalid URL."

        response = requests.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0"
            },
            timeout=10,
            allow_redirects=False
        )

        response.raise_for_status()

        content_type = response.headers.get(
            "Content-Type", ""
        )

        if "text/html" not in content_type.lower():
            return "Unsupported webpage content."

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        for element in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header"
        ]):
            element.decompose()

        text = soup.get_text(
            separator=" ",
            strip=True
        )

        return text[:12000]

    except Exception as e:
        return f"Error reading webpage: {e}"

def get_response(url: str, timeout: int = 15, allow_redirects: bool = False) -> str: 
    """This tool sends a get request to any website
    
    You can use this tool to check if a website is up or not.

    Args:
        url: URL of the webpage(Use http:// or https:// at the first).
        timeout: seconds to wait for website's response
        allow_redirects: set True if you accept website's redirects

    Returns:
        Tells you wheter the request got accepted or not
    """
    try:
        req_status = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=timeout,
            allow_redirects=allow_redirects
        ).status_code

        return f"website is up(request status: {req_status})" if req_status == 200 else f"Not 200(request status: {req_status})"
    except Exception as exc:
        return f"ERROR: {exc}"


def http_request(url: str, method: str = "GET", params: dict | None = None,
                 headers: dict | None = None, json_body=None, body: str | None = None,
                 timeout: int = 15, allow_redirects: bool = False,
                 max_chars: int = 12000) -> str:
    """Send an HTTP request and return its status, headers, and response body.

    Use ``json_body`` for JSON APIs and ``body`` for a raw text request body.
    Only HTTP and HTTPS URLs are accepted. Binary response bodies are omitted.

    Args:
        url: URL to request. Must start with ``http://`` or ``https://``.
        method: HTTP method, such as GET, POST, PUT, PATCH, DELETE, or HEAD.
        params: Optional query-string parameters as a dictionary.
        headers: Optional request headers as a dictionary.
        json_body: Optional JSON-serializable request body. Do not use with body.
        body: Optional raw text request body. Do not use with json_body.
        timeout: Seconds to wait for the response (default 15).
        allow_redirects: Follow redirects when True (default False).
        max_chars: Maximum response body characters to return (default 12000).

    Returns:
        A formatted response containing the status code, final URL, selected
        response headers, and a text or JSON response body.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return "ERROR: URL must use a valid http:// or https:// address"
    if json_body is not None and body is not None:
        return "ERROR: provide either json_body or body, not both"
    if not isinstance(method, str) or not method.strip():
        return "ERROR: method cannot be empty"

    method = method.strip().upper()
    allowed_methods = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}
    if method not in allowed_methods:
        return f"ERROR: unsupported HTTP method: {method}"

    try:
        response = requests.request(
            method=method,
            url=url,
            params=params,
            headers=headers or {"User-Agent": "Local-Agent/1.0"},
            json=json_body,
            data=body,
            timeout=timeout,
            allow_redirects=allow_redirects,
        )
        content_type = response.headers.get("Content-Type", "")
        selected_headers = {
            key: value for key, value in response.headers.items()
            if key.lower() in {"content-type", "content-length", "location", "server", "retry-after"}
        }
        result = {
            "status_code": response.status_code,
            "reason": response.reason,
            "url": response.url,
            "headers": selected_headers,
        }
        is_text = (not content_type or content_type.lower().startswith("text/")
                   or "json" in content_type.lower() or "xml" in content_type.lower()
                   or "javascript" in content_type.lower())
        if is_text:
            text = response.text
            if "json" in content_type.lower():
                try:
                    result["body"] = json.loads(text)
                except json.JSONDecodeError:
                    result["body"] = text[:max_chars]
            else:
                result["body"] = text[:max_chars]
            if len(text) > max_chars:
                result["body_truncated"] = True
        else:
            result["body"] = "[binary response body omitted]"
        return json.dumps(result, ensure_ascii=False, indent=2, default=str)
    except requests.RequestException as exc:
        return f"ERROR: HTTP request failed: {type(exc).__name__}: {exc}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"


def download_file(url: str, destination: str | Path, timeout: int = 30,
                  max_bytes: int = 50_000_000) -> str:
    """Download an HTTP or HTTPS resource to a local file.

    The response is streamed to a temporary file and moved into place only
    after the download completes. Existing destination files are overwritten.

    Args:
        url: HTTP or HTTPS URL to download.
        destination: Local path where the downloaded file will be saved.
        timeout: Seconds to wait for connection and data (default 30).
        max_bytes: Maximum allowed download size (default 50,000,000 bytes).

    Returns:
        A success message containing the destination and byte count, or an error.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return "ERROR: URL must use a valid http:// or https:// address"
    if max_bytes <= 0:
        return "ERROR: max_bytes must be greater than zero"

    target = Path(destination)
    if target.exists() and target.is_dir():
        return f"ERROR: destination is a directory: {destination}"
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".part")

    try:
        response = requests.get(
            url,
            headers={"User-Agent": "Local-Agent/1.0"},
            timeout=timeout,
            allow_redirects=True,
            stream=True,
        )
        response.raise_for_status()
        content_length = response.headers.get("Content-Length")
        if content_length:
            try:
                if int(content_length) > max_bytes:
                    return f"ERROR: download is larger than max_bytes ({max_bytes})"
            except ValueError:
                pass

        total = 0
        with temporary.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=64 * 1024):
                if not chunk:
                    continue
                total += len(chunk)
                if total > max_bytes:
                    return f"ERROR: download exceeded max_bytes ({max_bytes})"
                handle.write(chunk)
        temporary.replace(target)
        return f"OK: downloaded {total} bytes to {target}"
    except requests.RequestException as exc:
        return f"ERROR: download failed: {type(exc).__name__}: {exc}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"
    finally:
        try:
            if temporary.exists():
                temporary.unlink()
        except OSError:
            pass
