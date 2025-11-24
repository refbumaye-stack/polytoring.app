import requests
import json
import time

def test_endpoint(url, params=None):
    print(f"Testing {url}...")
    try:
        response = requests.get(url, params=params, timeout=5)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                print(f"Received list of {len(data)} items")
                if len(data) > 0:
                    print("Sample item:", json.dumps(data[0], indent=2))
            else:
                print("Received data:", json.dumps(data, indent=2)[:500])
        else:
            print("Error:", response.text)
    except Exception as e:
        print(f"Exception: {e}")
    print("-" * 50)

# 1. Try Gamma API (often used for markets, maybe trades?)
test_endpoint("https://gamma-api.polymarket.com/events", {"limit": 5})

# 2. Try CLOB API public trades (if exists without auth)
test_endpoint("https://clob.polymarket.com/trades", {"limit": 5})

# 3. Try Data API mentioned in search
test_endpoint("https://data-api.polymarket.com/trades", {"limit": 5})

# 4. Try to find a specific market to get trades for (e.g. Trump)
# First get a market ID from Gamma
print("Fetching a market ID...")
try:
    resp = requests.get("https://gamma-api.polymarket.com/events?limit=1&slug=presidential-election-winner-2024")
    if resp.status_code == 200:
        events = resp.json()
        if events:
            market_id = events[0]['markets'][0]['id']
            print(f"Market ID: {market_id}")
            # Try to get trades for this market
            test_endpoint("https://clob.polymarket.com/trades", {"market": market_id})
except Exception as e:
    print(e)
