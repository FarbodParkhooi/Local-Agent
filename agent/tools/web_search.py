from ddgs import DDGS

def search_web_text(query: str, region: str = "us-en", timelimit: str | None = None, max_results: int | None = 10, page: int = 1, block_desc: bool = False):
    """This tool searchs the internet

    BE CAREFUL: websites descriptions may be too long and result may be trimmed!
    You can set block_desc=False to prevent seeing them.

    Args:
        query: text search query.
        region: us-en, uk-en, ru-ru, etc. Defaults to us-en.
        timelimit: d, w, m, y.
        max_results: maximum number of results. Defaults to 10.
        page: page of results. Defaults to 1.

    Returns:
        A list of all find websites and their description.
    """
    results = DDGS().text(
        query=query, 
        max_results=max_results,
        region=region,
        timelimit=timelimit,
        page=page,
        safesearch="off")
    output = ""

    try:
        if results:
            if not block_desc:
                for id, result in enumerate(results, start=1):
                    output += f"[{id}] Title: {result["title"]}(url:{result["href"]}):\nDescription: {results["body"]}\n"
            else:
                for id, result in enumerate(results, start=1):
                    output += f"[{id}] Title: {result["title"]}(url:{result["href"]})\n"
            return output
        else:
            return "ERROR: nothing have been found"
    except Exception as exc:
        return f"ERROR: {exc}"
