import requests
import json
from datetime import datetime

url = "https://gamma-api.polymarket.com/events"
params = {
    "limit": 500,  # Fetch more to be sure
    "active": True
}

print(f"Fetching from {url}...")
try:
    r = requests.get(url, params=params, timeout=10)
    data = r.json()
    print(f"Got {len(data)} events.")
except Exception as e:
    print(f"Error: {e}")
    exit()

search_terms = ["panthers", "49ers", "cavaliers", "raptors", "nba", "nfl"]
found_count = 0

print("\nSearching for specific games...")
for e in data:
    title = e.get('title', '')
    title_lower = title.lower()
    
    # Check if this event matches our interest
    if any(term in title_lower for term in search_terms):
        print(f"\nTitle: {title}")
        print(f"Slug: {e.get('slug')}")
        print(f"Start Date: {e.get('startDate')}")
        print(f"End Date: {e.get('endDate')}")
        
        # Parse date
        start_date = e.get('startDate')
        if start_date:
            try:
                dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                print(f"Parsed Start (UTC): {dt}")
                print(f"Timestamp: {dt.timestamp()}")
                print(f"Current Time: {datetime.now().timestamp()}")
            except Exception as ex:
                print(f"Date parse error: {ex}")
        
        found_count += 1

if found_count == 0:
    print("No matching events found in the first 500 items.")
