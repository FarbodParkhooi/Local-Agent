from urllib.parse import urlparse
from bs4 import BeautifulSoup
from ddgs import DDGS
import requests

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
