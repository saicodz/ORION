
from ddgs import DDGS


def search_web(query, max_results=5):

    try:
        results = DDGS().text(
            query,
            max_results=max_results
        )

        formatted_results = []

        for item in results:

            formatted_results.append({
                "title": item.get("title", ""),
                "body": item.get("body", ""),
                "url": item.get("href", "")
            })

        return formatted_results

    except Exception as error:

        print("Web Search Error:", error)

        return []
if __name__ == "__main__":

    query = input("Enter your search query: ")

    results = search_web(query)

    if not results:
        print("\nNo search results found.")

    for index, result in enumerate(results, start=1):

        print(f"\n{index}. {result['title']}")
        print(result["body"])
        print(result["url"])
