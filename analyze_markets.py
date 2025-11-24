import requests
import json
from collections import defaultdict

# Test recent trades
response = requests.get("https://data-api.polymarket.com/trades", params={"limit": 100})
trades = response.json()

# Group by market
markets = defaultdict(list)
for trade in trades:
    market_name = trade.get('title', 'Unknown')
    markets[market_name].append({
        'wallet': trade.get('proxyWallet'),
        'timestamp': trade.get('timestamp'),
        'side': trade.get('side')
    })

print(f"Total unique markets in last 100 trades: {len(markets)}")
print("\nMarkets with most trades:")
for market, trades_list in sorted(markets.items(), key=lambda x: len(x[1]), reverse=True)[:10]:
    unique_traders = len(set(t['wallet'] for t in trades_list))
    buy_count = sum(1 for t in trades_list if t['side'] == 'BUY')
    print(f"  {market[:60]}: {len(trades_list)} trades, {unique_traders} unique traders, {buy_count} buys")
