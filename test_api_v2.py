import requests
import json

def test_endpoint(name, url, params=None):
    print(f"--- Testing {name} ---")
    try:
        response = requests.get(url, params=params, timeout=10)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                print(f"Got list of {len(data)} items")
                if data:
                    print("First item keys:", data[0].keys())
            else:
                print("Got object with keys:", data.keys())
        else:
            print("Error:", response.text[:200])
    except Exception as e:
        print(f"Exception: {e}")

# Test CLOB Trades
test_endpoint("CLOB Trades", "https://clob.polymarket.com/trades", {"limit": 5})

# Test Data API Trades
test_endpoint("Data API Trades", "https://data-api.polymarket.com/trades", {"limit": 5})

# Test Gamma Market to get an ID
try:
    resp = requests.get("https://gamma-api.polymarket.com/events?limit=1&slug=presidential-election-winner-2024")
    if resp.status_code == 200:
        market_id = resp.json()[0]['markets'][0]['id']
        print(f"\nGot Market ID: {market_id}")
        test_endpoint("CLOB Market Trades", "https://clob.polymarket.com/trades", {"market": market_id})
except Exception as e:
    print(e)
