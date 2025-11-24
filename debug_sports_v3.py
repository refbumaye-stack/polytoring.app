import requests
from datetime import datetime, timedelta, timezone

# Use UTC for API
now = datetime.now(timezone.utc)
start_min = (now - timedelta(days=1)).isoformat()

print(f"Requesting events after: {start_min}")

url = "https://gamma-api.polymarket.com/events"
params = {
    "limit": 50,
    "active": "true",
    "closed": "false",
    "start_date_min": start_min,
    "order": "startDate",
    "ascending": "true"
}

try:
    r = requests.get(url, params=params, timeout=10)
    data = r.json()
    print(f"Got {len(data)} events.")
except Exception as e:
    print(f"Error: {e}")
    exit()

target_keywords = ['nba', 'nfl', 'football', 'soccer']
found = 0

print("\nChecking for target sports...")
for e in data:
    title = e.get('title', '')
    title_lower = title.lower()
    
    if any(kw in title_lower for kw in target_keywords):
        print(f"MATCH: {title}")
        print(f"  Start: {e.get('startDate')}")
        found += 1
        if found >= 10: break

if found == 0:
    print("No sports found in filtered results.")
    print("First 5 titles:")
    for e in data[:5]:
        print(f"- {e.get('title')} ({e.get('startDate')})")
