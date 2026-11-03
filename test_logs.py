
from app.log_tools import search_logs

for keyword in ["ERROR", "database", "INFO"]:
    results = search_logs(keyword)

    print(f"\nSearching for: {keyword}")
    print(f"Matches found: {len(results)}")

    for line in results:
        print(line)
