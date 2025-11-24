import requests
import json

resp = requests.get("https://data-api.polymarket.com/trades", params={"limit": 1})
if resp.status_code == 200:
    with open("trade_sample.json", "w", encoding="utf-8") as f:
        json.dump(resp.json()[0], f, indent=2)
