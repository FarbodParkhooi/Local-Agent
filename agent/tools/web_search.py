from ddgs import DDGS


from ddgs import DDGS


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

