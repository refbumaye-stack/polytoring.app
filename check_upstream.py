import requests
import json

def test_data_api():
    print("Testing Data API...")
    url = "https://data-api.polymarket.com/trades"
    try:
        resp = requests.get(url, params={"limit": 5}, timeout=5)
        if resp.status_code == 200:
            print("Data API Success!")
            data = resp.json()
            print(json.dumps(data[0], indent=2))
            return True
    except Exception as e:
        print(f"Data API Failed: {e}")
    return False

def test_goldsky_subgraph():
    print("Testing Goldsky Subgraph...")
    url = "https://api.goldsky.com/api/public/project_cl6mb8i9h0003e201j6li0diw/subgraphs/activity-subgraph/0.0.4/gn"
    query = """
    {
      transactions(first: 5, orderBy: timestamp, orderDirection: desc) {
        id
        timestamp
        market {
          question
        }
        tradeAmount
        type
        user {
          id
        }
      }
    }
    """
    try:
        resp = requests.post(url, json={"query": query}, timeout=5)
        if resp.status_code == 200:
            print("Goldsky Subgraph Success!")
            print(json.dumps(resp.json(), indent=2))
            return True
        else:
            print(f"Goldsky Failed: {resp.status_code} {resp.text}")
    except Exception as e:
        print(f"Goldsky Failed: {e}")
    return False

if __name__ == "__main__":
    if not test_data_api():
        test_goldsky_subgraph()
