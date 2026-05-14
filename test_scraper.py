import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from rejust_scraper import search_rejust

print("Searching rejust.ro for 'divort'...")
try:
    results = search_rejust("divort", max_results=20)
    print(f"Got {len(results)} results")
    for r in results[:5]:
        print(f"  {r['titlu']} | {r['data']}")
except Exception as e:
    print(f"ERROR: {e}")
