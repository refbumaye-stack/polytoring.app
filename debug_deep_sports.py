import requests
import json
from datetime import datetime, timedelta, timezone

# Use UTC
now = datetime.now(timezone.utc)
start_min = (now - timedelta(days=1)).isoformat()

url = "https://gamma-api.polymarket.com/events"
params = {
    "limit": 50,
    "active": "true",
    "closed": "false",
    "start_date_min": start_min,
    "order": "startDate",
    "ascending": "true"
}

print(f"Fetching events from {url}...")
try:
    r = requests.get(url, params=params, timeout=10)
    data = r.json()
    print(f"Got {len(data)} events.\n")
except Exception as e:
    print(f"Error: {e}")
    exit()

print("--- First 20 Events Analysis ---")
for i, e in enumerate(data[:20]):
    title = e.get('title', 'No Title')
    start = e.get('startDate', 'No Date')
    tags = e.get('tags', [])
    tag_labels = [t.get('label') for t in tags if isinstance(t, dict)]
    markets = e.get('markets', [])
    market_count = len(markets)
    
    print(f"{i+1}. {title}")
    print(f"   Start: {start}")
    print(f"   Tags: {tag_labels}")
    print(f"   Markets: {market_count}")
    print("-" * 40)

# Check specifically for NBA/NFL keywords in ANY field
keywords = ['nba', 'nfl', 'football', 'soccer']
print(f"\n--- Searching for {keywords} in ALL data ---")
found_count = 0
for e in data:
    dump = json.dumps(e).lower()
    if any(k in dump for k in keywords):
        title = e.get('title')
        start = e.get('startDate')
        tags = [t.get('label') for t in e.get('tags', []) if isinstance(t, dict)]
        print(f"FOUND: {title}")
        print(f"   Start: {start}")
        print(f"   Tags: {tags}")
        found_count += 1
        if found_count >= 10: break
