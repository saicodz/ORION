from ddgs import DDGS


def search_web(query, max_results=5):
    if not isinstance(query, str) or not query.strip():
        return []

    try:
        results = DDGS().text(
            query.strip(),
            max_results=max(1, min(int(max_results), 5))
        )

        formatted_results = []

        for item in results or []:
            formatted_results.append({
                "title": item.get("title", ""),
                "body": item.get("body", ""),
                "url": item.get("href", "")
            })

        return formatted_results

    except Exception as error:
        print(f"Web search error: {type(error).__name__}: {error}")
        return []