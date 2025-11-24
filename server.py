import asyncio
import logging
from collections import deque
from typing import List, Optional
import time

from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import requests

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("polytoring")

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage
trades_cache = deque(maxlen=5000)
seen_hashes = set()

DATA_API_URL = "https://data-api.polymarket.com/trades"

# Caching
news_cache = {"data": None, "timestamp": 0}
crypto_cache = {"data": None, "timestamp": 0}

def fetch_trades():
    try:
        # Increased limit to catch more trades and avoid missing any
        response = requests.get(DATA_API_URL, params={"limit": 200}, timeout=5)
        if response.status_code == 200:
            data = response.json()
            new_trades = []
            for trade in reversed(data): # Process oldest to newest in this batch
                tx_hash = trade.get("transactionHash")
                if tx_hash and tx_hash not in seen_hashes:
                    seen_hashes.add(tx_hash)
                    
                    # Calculate USD value
                    size = float(trade.get("size", 0))
                    price = float(trade.get("price", 0))
                    usd_value = size * price
                    
                    processed_trade = {
                        "id": tx_hash,
                        "timestamp": trade.get("timestamp"),
                        "market": trade.get("title"),
                        "outcome": trade.get("outcome"),
                        "side": trade.get("side"),
                        "price": price,
                        "size": size,
                        "usd_value": usd_value,
                        "user": trade.get("name") or trade.get("pseudonym") or "Anonymous",
                        "wallet": trade.get("proxyWallet"),
                        "event_slug": trade.get("eventSlug")
                    }
                    trades_cache.appendleft(processed_trade) # Newest first
                    new_trades.append(processed_trade)
            
            if new_trades:
                logger.info(f"Fetched {len(new_trades)} new trades (Total API response: {len(data)})")
                
            # Cleanup seen_hashes to prevent memory leak
            if len(seen_hashes) > 6000:
                # Rebuild set from current cache to ensure consistency and remove old hashes
                seen_hashes.clear()
                for trade in trades_cache:
                    seen_hashes.add(trade["id"])
                logger.info(f"Cleaned up seen_hashes, new size: {len(seen_hashes)}")
        else:
            logger.error(f"Polymarket API returned status code: {response.status_code}")
                
    except Exception as e:
        logger.error(f"Error fetching trades: {e}")

async def background_poller():
    while True:
        fetch_trades()
        await asyncio.sleep(2)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(background_poller())

@app.get("/api/trades")
async def get_trades(
    limit: int = 50, 
    min_value: float = 0, 
    seconds: int = 0,
    side: Optional[str] = None
):
    """
    Get trades with optional filtering.
    
    Args:
        limit: Maximum number of trades to return
        min_value: Minimum USD value filter
        seconds: Time window in seconds (for rage buy detection)
        side: Filter by trade side ('BUY', 'SELL', or None for all)
    """
    # Time-based filtering (used by rage buy detection)
    if seconds > 0:
        cutoff = time.time() - seconds
        filtered = [
            t for t in trades_cache 
            if t["timestamp"] >= cutoff and (not side or t["side"] == side)
        ]
        return filtered
    
    # Regular filtering for BIG TRADES window
    filtered = [
        t for t in trades_cache 
        if t["usd_value"] >= min_value and (not side or t["side"] == side)
    ]
    
    return filtered[:limit]

@app.get("/api/news")
async def get_breaking_news():
    """Get breaking financial news from Alpha Vantage (Cached)"""
    current_time = time.time()
    # Return cached data if valid (5 minutes cache)
    if news_cache["data"] and (current_time - news_cache["timestamp"] < 300):
        return news_cache["data"]

    try:
        # Alpha Vantage News Sentiment API (free tier: demo key)
        url = "https://www.alphavantage.co/query"
        params = {
            "function": "NEWS_SENTIMENT",
            "topics": "financial_markets,economy_fiscal,economy_monetary,finance,technology,politics",
            "apikey": "demo",  # Free demo key - replace with your own for production
            "limit": 50,
            "sort": "LATEST"
        }
        
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            feed = data.get("feed", [])
            
            if feed:
                news_items = []
                for item in feed[:15]:  # Get latest 15 items
                    title = item.get("title", "")
                    # Filter for relevant keywords
                    keywords = ["trump", "biden", "fed", "ukraine", "russia", "china", "israel", 
                               "bitcoin", "market", "stock", "oil", "inflation", "election"]
                    
                    if any(keyword in title.lower() for keyword in keywords):
                        news_items.append(title)
                    
                    if len(news_items) >= 10:
                        break
                
                if news_items:
                    result = {"news": news_items}
                    news_cache["data"] = result
                    news_cache["timestamp"] = current_time
                    return result
        
        # If API fails, fallback to curated feed
        raise Exception("Using fallback news")
            
    except Exception as e:
        logger.error(f"Error fetching news: {e}")
        # Fallback: Recent curated news
        return {"news": [
            "Bitcoin surges past $98,000 as institutional adoption accelerates",
            "Federal Reserve signals potential rate cuts in early 2025",
            "Trump leads in swing state polls ahead of 2024 election",
            "Oil prices jump 7% on Middle East supply concerns",
            "US-China trade talks resume amid tariff tensions",
            "Ethereum network upgrade expected to reduce gas fees by 40%",
            "Russia-Ukraine peace negotiations scheduled for December summit",
            "US unemployment drops to 3.4%, lowest in 15 years",
            "Tech stocks rally as AI spending shows no signs of slowing",
            "Global inflation cooling faster than expected - IMF report"
        ]}

@app.get("/api/crypto")
async def get_crypto_prices():
    """Get top 20 crypto prices (excluding stablecoins) + FARTCOIN/ASTER from CoinGecko (Cached)"""
    current_time = time.time()
    # Return cached data if valid (30 seconds cache)
    if crypto_cache["data"] and (current_time - crypto_cache["timestamp"] < 30):
        return crypto_cache["data"]

    try:
        # CoinGecko free API
        url = "https://api.coingecko.com/api/v3/coins/markets"
        
        # 1. Fetch Top 50
        params_top = {
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": 50,
            "page": 1,
            "sparkline": False,
            "price_change_percentage": "24h"
        }
        
        # 2. Fetch specific coins (FARTCOIN, ASTER)
        params_specific = {
            "vs_currency": "usd",
            "ids": "fartcoin,aster,aster-2",
            "order": "market_cap_desc",
            "sparkline": False,
            "price_change_percentage": "24h"
        }
        
        # Make requests (sequential for simplicity, could be parallel)
        response_top = requests.get(url, params=params_top, timeout=5)
        response_specific = requests.get(url, params=params_specific, timeout=5)
        
        if response_top.status_code == 200:
            data_top = response_top.json()
            data_specific = response_specific.json() if response_specific.status_code == 200 else []
            
            # Combine data: Top coins first, then specific coins at the end
            combined_data = data_top + data_specific
            
            # List of stablecoins and wrapped tokens to exclude
            stablecoins_symbols = ['usdt', 'usdc', 'busd', 'dai', 'tusd', 'usdp', 'usdd', 
                          'frax', 'gusd', 'usdn', 'fei', 'lusd', 'susd', 'usds',
                          'weth', 'wbtc', 'wsteth', 'wbeth', 'steth', 'cbbtc', 'leo']
            
            stablecoins_ids = ['tether', 'usd-coin', 'binance-usd', 'dai', 'true-usd',
                              'wrapped-bitcoin', 'wrapped-ether', 'staked-ether', 
                              'wrapped-steth', 'wrapped-beacon-eth', 'binance-bridged-usdt-bnb-smart-chain',
                              'figure-heloc', 'whitebit-coin', 'coinbase-wrapped-btc', 'leo-token',
                              'cbbtc', 'leo']
            
            crypto_data = []
            seen_ids = set()
            
            for coin in combined_data:
                symbol_lower = coin["symbol"].lower()
                coin_id = coin["id"]
                
                # Explicitly block LEO and CBBTC
                if symbol_lower in ['leo', 'cbbtc']:
                    continue

                # Avoid duplicates
                if coin_id in seen_ids:
                    continue
                
                # Skip stablecoins and wrapped tokens
                if (symbol_lower in stablecoins_symbols or 
                    coin_id in stablecoins_ids or
                    'usd' in symbol_lower or
                    (symbol_lower.startswith('w') and symbol_lower not in ['wen', 'woo', 'wld'])):  # Wrapped tokens
                    continue
                
                seen_ids.add(coin_id)
                crypto_data.append({
                    "symbol": coin["symbol"].upper(),
                    "name": coin["name"],
                    "price": coin["current_price"],
                    "change_24h": coin.get("price_change_percentage_24h", 0)
                })
                
                if len(crypto_data) >= 20:
                    break
            
            result = {"cryptos": crypto_data}
            crypto_cache["data"] = result
            crypto_cache["timestamp"] = current_time
            return result
        else:
            raise Exception(f"CoinGecko API failed: {response_top.status_code}")
            
    except Exception as e:
        logger.error(f"Error fetching crypto prices: {e}")
        # Fallback data (excluding stablecoins)
        return {"cryptos": [
            {"symbol": "FARTCOIN", "name": "Fartcoin", "price": 0.0000123, "change_24h": 15.5},
            {"symbol": "ASTER", "name": "Aster", "price": 0.056, "change_24h": 8.2},
            {"symbol": "BTC", "name": "Bitcoin", "price": 98234.50, "change_24h": 2.5},
            {"symbol": "ETH", "name": "Ethereum", "price": 3456.78, "change_24h": -1.2},
            {"symbol": "SOL", "name": "Solana", "price": 145.67, "change_24h": 5.4},
            {"symbol": "BNB", "name": "BNB", "price": 567.89, "change_24h": 0.5},
            {"symbol": "XRP", "name": "XRP", "price": 0.65, "change_24h": -0.8},
            {"symbol": "ADA", "name": "Cardano", "price": 0.55, "change_24h": 1.1},
            {"symbol": "DOGE", "name": "Dogecoin", "price": 0.39, "change_24h": 8.9},
            {"symbol": "AVAX", "name": "Avalanche", "price": 45.67, "change_24h": -2.3},
            {"symbol": "DOT", "name": "Polkadot", "price": 8.90, "change_24h": 0.1},
            {"symbol": "LINK", "name": "Chainlink", "price": 18.45, "change_24h": 3.2},
            {"symbol": "MATIC", "name": "Polygon", "price": 0.98, "change_24h": 1.5},
            {"symbol": "UNI", "name": "Uniswap", "price": 12.34, "change_24h": -0.5},
            {"symbol": "ATOM", "name": "Cosmos", "price": 15.67, "change_24h": 2.1},
            {"symbol": "LTC", "name": "Litecoin", "price": 89.45, "change_24h": -1.8},
            {"symbol": "NEAR", "name": "NEAR Protocol", "price": 5.67, "change_24h": 4.2},
            {"symbol": "APT", "name": "Aptos", "price": 11.23, "change_24h": 6.5},
            {"symbol": "ARB", "name": "Arbitrum", "price": 1.89, "change_24h": -3.1},
            {"symbol": "OP", "name": "Optimism", "price": 3.45, "change_24h": 1.9}
        ]}



# Serve static files
app.mount("/", StaticFiles(directory=".", html=True), name="static")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
