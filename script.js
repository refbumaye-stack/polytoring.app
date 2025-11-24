// State
let trades = [];
let rageBuysCache = new Map();
let minTradeAmount = 500;
let filterSide = 'ALL';
let searchQuery = '';
let lastTradeId = null;

// Rage Buy Settings
let rageTimeWindow = 5;
let rageMinTraders = 10;

// DOM Elements
const tradesList = document.getElementById('big-trades-list');
const rageList = document.getElementById('rage-buy-list');
const amountFilterBtns = document.querySelectorAll('.filter-buttons:not(.side-filters) .filter-btn');
const sideFilterBtns = document.querySelectorAll('.side-filters .filter-btn');
const searchInput = document.getElementById('trade-search');
const tickerNews = document.querySelector('#ticker-news .ticker-content');
const tickerCrypto = document.querySelector('#ticker-crypto .ticker-content');


// Rage Buy Controls
const rageTimeSlider = document.getElementById('rage-time');
const rageTimeVal = document.getElementById('rage-time-val');
const rageTradersSlider = document.getElementById('rage-traders');
const rageTradersVal = document.getElementById('rage-traders-val');

// Maximum rage buy items to keep in the list
const MAX_RAGE_BUYS = 50;

// Helper Functions
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(amount);
}

function truncateWallet(wallet) {
    if (!wallet) return 'Unknown';
    return wallet.substring(0, 6) + '...' + wallet.substring(wallet.length - 4);
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        console.log('Copied:', text);
    });
}

// Rendering
function renderTradeItem(trade) {
    const div = document.createElement('div');
    div.className = 'trade-item';

    const sideClass = trade.side === 'BUY' ? 'buy' : 'sell';
    const sideLabel = trade.side === 'BUY' ? 'BOUGHT' : 'SOLD';

    // Determine flame count and class based on USD value - only for BUY trades
    let flameEmoji = '';
    let flameClass = '';
    if (trade.side === 'BUY') {
        if (trade.usd_value >= 10000) {
            flameEmoji = ' 🔥🔥🔥';
            flameClass = 'flame-3';
        } else if (trade.usd_value >= 5000) {
            flameEmoji = ' 🔥🔥';
            flameClass = 'flame-2';
        } else if (trade.usd_value >= 2500) {
            flameEmoji = ' 🔥';
            flameClass = 'flame-1';
        }
    }

    // Add flame class to div
    if (flameClass) {
        div.className += ` ${flameClass}`;
    }

    const marketLink = trade.event_slug ? `https://polymarket.com/event/${trade.event_slug}` : '#';
    const userLink = trade.wallet ? `https://polymarket.com/profile/${trade.wallet}` : '#';

    div.innerHTML = `
        <div class="trade-info">
            <a href="${marketLink}" target="_blank" class="market-name" title="${trade.market}">${trade.market}</a>
            <div class="trade-details">
                <span class="outcome ${sideClass}">${sideLabel} ${trade.outcome}</span>
                <span class="price">@ ${trade.price.toFixed(2)}¢</span>
            </div>
            <div class="user-info">
                <a href="${userLink}" target="_blank" class="username">👤 @${trade.user}</a>
                <span class="wallet-address" onclick="copyToClipboard('${trade.wallet}')" title="Click to copy">
                    ${truncateWallet(trade.wallet)} 📋
                </span>
            </div>
        </div>
        <div class="trade-amount-container">
            <div class="trade-amount ${sideClass}">
                ${formatCurrency(trade.usd_value)}${flameEmoji}
            </div>
            <div class="time-ago">${new Date(trade.timestamp * 1000).toLocaleTimeString()}</div>
        </div>
    `;
    return div;
}

function renderRageBuyItem(rageBuy) {
    const div = document.createElement('div');
    div.className = 'rage-item';
    div.dataset.marketKey = rageBuy.id;

    // Determine runner emoji count based on trader count
    let runnerEmoji = '🏃';
    if (rageBuy.trader_count >= 30) {
        runnerEmoji = '🏃🏃🏃';
    } else if (rageBuy.trader_count >= 20) {
        runnerEmoji = '🏃🏃';
    }

    const marketLink = rageBuy.event_slug ? `https://polymarket.com/event/${rageBuy.event_slug}` : '#';

    div.innerHTML = `
        <div class="trade-info">
            <a href="${marketLink}" target="_blank" class="market-name" title="${rageBuy.market}">${rageBuy.market}</a>
            <div class="trade-details">
                <span class="outcome buy">${runnerEmoji} BUYING: ${rageBuy.outcome}</span>
            </div>
            <div class="user-info">
                <span>First: ${new Date(rageBuy.first_trade).toLocaleTimeString()}</span>
                <span>•</span>
                <span>Last: ${new Date(rageBuy.last_trade).toLocaleTimeString()}</span>
            </div>
        </div>
        <div class="trade-amount-container">
            <div class="trade-amount buy">
                ${rageBuy.trader_count} Traders
            </div>
            <div class="time-ago">${rageBuy.duration.toFixed(1)}s</div>
        </div>
    `;
    return div;
}

async function fetchTrades() {
    try {
        // Build query parameters
        let queryParams = `limit=100&min_value=${minTradeAmount}`;

        // Add side filter if not ALL
        if (filterSide !== 'ALL') {
            queryParams += `&side=${filterSide}`;
        }

        const response = await fetch(`/api/trades?${queryParams}`);
        const newTrades = await response.json();

        // Only apply search filter on client side (can't do this efficiently on backend)
        const filtered = newTrades.filter(t => {
            if (!searchQuery) return true;
            const q = searchQuery.toLowerCase();
            return (t.market && t.market.toLowerCase().includes(q)) ||
                (t.user && t.user.toLowerCase().includes(q)) ||
                (t.wallet && t.wallet.toLowerCase().includes(q));
        });

        if (filtered.length > 0) {
            const latestId = filtered[0].id;
            if (latestId !== lastTradeId) {
                lastTradeId = latestId;
                tradesList.innerHTML = '';
                filtered.slice(0, 50).forEach(trade => {
                    tradesList.appendChild(renderTradeItem(trade));
                });
            }
        }
    } catch (error) {
        console.error("Failed to fetch trades:", error);
    }
}

async function detectRageBuys() {
    try {
        const response = await fetch(`/api/trades?seconds=${Math.max(rageTimeWindow * 2, 60)}`);
        const recentTrades = await response.json();

        const buyTrades = recentTrades.filter(t => t.side === 'BUY');

        const marketOutcomeGroups = {};

        buyTrades.forEach(trade => {
            // Filter out short-term crypto up/down markets  
            const marketName = trade.market || '';
            const isShortTermCrypto = marketName.includes('Up or Down') &&
                (marketName.includes('AM-') || marketName.includes('PM-'));

            if (isShortTermCrypto) {
                return;
            }

            const marketKey = trade.event_slug || trade.market;
            const outcomeKey = `${marketKey}::${trade.outcome}`;

            if (!marketOutcomeGroups[outcomeKey]) {
                marketOutcomeGroups[outcomeKey] = {
                    market: trade.market,
                    event_slug: trade.event_slug,
                    outcome: trade.outcome,
                    trades: []
                };
            }

            marketOutcomeGroups[outcomeKey].trades.push({
                wallet: trade.wallet,
                timestamp: trade.timestamp
            });
        });

        for (const [outcomeKey, data] of Object.entries(marketOutcomeGroups)) {
            const sortedTrades = data.trades.sort((a, b) => a.timestamp - b.timestamp);

            for (let i = 0; i < sortedTrades.length; i++) {
                const windowStart = sortedTrades[i].timestamp;
                const windowEnd = windowStart + rageTimeWindow;

                const tradesInWindow = [];
                const uniqueTraders = new Set();

                for (let j = i; j < sortedTrades.length; j++) {
                    if (sortedTrades[j].timestamp <= windowEnd) {
                        tradesInWindow.push(sortedTrades[j]);
                        uniqueTraders.add(sortedTrades[j].wallet);
                    } else {
                        break;
                    }
                }

                if (uniqueTraders.size >= rageMinTraders) {
                    const actualDuration = tradesInWindow[tradesInWindow.length - 1].timestamp - tradesInWindow[0].timestamp;

                    const timeBucket = Math.floor(windowStart / 60);
                    const rageBuyId = `${outcomeKey}_${timeBucket}`;

                    if (!rageBuysCache.has(rageBuyId) ||
                        rageBuysCache.get(rageBuyId).trader_count < uniqueTraders.size) {

                        rageBuysCache.set(rageBuyId, {
                            market: data.market,
                            event_slug: data.event_slug,
                            outcome: data.outcome,
                            trader_count: uniqueTraders.size,
                            duration: actualDuration,
                            first_trade: tradesInWindow[0].timestamp * 1000,
                            last_trade: tradesInWindow[tradesInWindow.length - 1].timestamp * 1000,
                            id: rageBuyId,
                            detected_at: Date.now()
                        });
                    }

                    break;
                }
            }
        }

        const allRageBuys = Array.from(rageBuysCache.values())
            .sort((a, b) => b.detected_at - a.detected_at);

        if (allRageBuys.length > MAX_RAGE_BUYS) {
            const toRemove = allRageBuys.slice(MAX_RAGE_BUYS);
            toRemove.forEach(rb => rageBuysCache.delete(rb.id));
        }

        rageList.innerHTML = '';
        const displayBuys = allRageBuys.slice(0, MAX_RAGE_BUYS);

        if (displayBuys.length === 0) {
            rageList.innerHTML = '<div class="empty-state"><p>No rage buys detected yet</p></div>';
        } else {
            displayBuys.forEach(rb => {
                rageList.appendChild(renderRageBuyItem(rb));
            });
        }

    } catch (error) {
        console.error("Failed to detect rage buys:", error);
    }
}

// Event Listeners
// Event Listeners
amountFilterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        amountFilterBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        minTradeAmount = parseInt(btn.dataset.min);
        lastTradeId = null;
        fetchTrades();
    });
});

sideFilterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        sideFilterBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        filterSide = btn.dataset.side;
        lastTradeId = null;
        fetchTrades();
    });
});

searchInput.addEventListener('input', (e) => {
    searchQuery = e.target.value;
    lastTradeId = null;
    fetchTrades();
});

rageTimeSlider.addEventListener('input', (e) => {
    rageTimeWindow = parseInt(e.target.value);
    rageTimeVal.textContent = rageTimeWindow;
});

rageTradersSlider.addEventListener('input', (e) => {
    rageMinTraders = parseInt(e.target.value);
    rageTradersVal.textContent = rageMinTraders;
});

// Ticker fetch functions
async function fetchNews() {
    try {
        const response = await fetch('/api/news');
        const data = await response.json();
        if (data.news && data.news.length > 0) {
            const newsHTML = data.news.map(item =>
                `<span class="ticker-item">🔴 ${item}</span>`
            ).join('');
            tickerNews.innerHTML = newsHTML;
        }
    } catch (error) {
        console.error('Failed to fetch news:', error);
    }
}

async function fetchCrypto() {
    try {
        const response = await fetch('/api/crypto');
        const data = await response.json();
        if (data.cryptos && data.cryptos.length > 0) {
            const cryptoHTML = data.cryptos.map(crypto => {
                const changeSymbol = crypto.change_24h >= 0 ? '▲' : '▼';
                const changeClass = crypto.change_24h >= 0 ? 'positive' : 'negative';
                const price = crypto.price >= 1 ? `$${crypto.price.toFixed(2)}` : `$${crypto.price.toFixed(6)}`;
                return `<span class="ticker-item">${crypto.symbol}: ${price} <span class="${changeClass}">${changeSymbol} ${Math.abs(crypto.change_24h).toFixed(2)}%</span></span>`;
            }).join('');
            tickerCrypto.innerHTML = cryptoHTML;
        }
    } catch (error) {
        console.error('Failed to fetch crypto:', error);
    }
}

// Update periodically
setInterval(fetchTrades, 1000); // Fetch trades every 1 second for real-time updates
setInterval(detectRageBuys, 3000); // Detect rage buys every 3 seconds
setInterval(fetchNews, 30000); // Update news every 30 seconds
setInterval(fetchCrypto, 10000); // Update crypto every 10 seconds

// Initial fetch
fetchTrades();
detectRageBuys();
fetchNews();
fetchCrypto();
