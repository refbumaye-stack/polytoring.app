// script-live.js – smooth incremental updates, no flicker, $500+ default filter
const API_URL = 'http://localhost:5000/api';
let trades = [];
let currentFilter = { type: 'all', amount: 500 }; // $500+ default
let searchQuery = '';
let startTime = Date.now();
let isDarkMode = localStorage.getItem('darkMode') === 'true';
let prevFilteredIds = [];

function init() {
    if (isDarkMode) document.body.classList.add('dark-mode');
    fetchTrades();
    setInterval(fetchTrades, 1000); // update every second
    startClock();
    startUptime();
    setupFilters();
    setupSearch();
    setupThemeToggle();
}

async function fetchTrades() {
    try {
        const response = await fetch(`${API_URL}/trades`);
        const data = await response.json();
        // Update only when we receive at least one trade – prevents empty list flicker
        if (data.success && data.trades && data.trades.length > 0) {
            const hasNewTrades = data.trades.length > trades.length ||
                (trades.length > 0 && data.trades[0].id !== trades[0].id);
            trades = data.trades;
            renderTrades(hasNewTrades);
        }
    } catch (error) {
        console.error('Error fetching trades:', error);
    }
}

function renderTrades(force = false) {
    // Compute filtered list (max 10 items)
    const filtered = trades.filter(t => {
        if (t.amount < currentFilter.amount) return false;
        if (currentFilter.type === 'buy' && t.side !== 'BUY') return false;
        if (currentFilter.type === 'sell' && t.side !== 'SELL') return false;
        if (searchQuery) {
            const q = searchQuery.toLowerCase();
            if (!t.market.toLowerCase().includes(q) &&
                !t.trader.toLowerCase().includes(q) &&
                !t.address.toLowerCase().includes(q)) return false;
        }
        return true;
    }).slice(0, 10);

    const list = document.getElementById('trade-list');

    // If forced (e.g., filter or search change), clear existing cards first
    if (force) {
        list.innerHTML = '';
        prevFilteredIds = [];
    }

    if (filtered.length === 0 && force) {
        // If forced and no results, ensure list is empty (already done above)
        return;
    }
    if (filtered.length === 0 && !force) return; // nothing to show and not forced, just return

    // Build set of existing IDs for quick lookup
    const existingIds = new Set();
    Array.from(list.children).forEach(child => {
        const id = child.getAttribute('data-id');
        if (id) existingIds.add(id);
    });

    // Prepend new cards (newest first) if not already present
    for (let i = filtered.length - 1; i >= 0; i--) {
        const t = filtered[i];
        if (!existingIds.has(t.id)) {
            const card = document.createElement('div');
            card.className = 'trade-card';
            card.setAttribute('data-id', t.id);
            card.innerHTML = `
                <div class="trader-info">
                    <div class="trader-label">Trader</div>
                    <a href="https://polymarket.com/profile/${t.address}" target="_blank" class="trader-name trader-link">${t.trader.startsWith('0x') ? 'Trader ' + t.address.slice(2, 8) : t.trader}</a>
                    <div class="trader-address" onclick="copyToClipboard('${t.address}')" title="Click to copy">${t.address.startsWith('0x') ? t.address.slice(0, 6) + '...' + t.address.slice(-4) : t.address}</div>
                </div>
                <div class="bet-info">
                    <div class="bet-label">Bet (Price)</div>
                    <div class="bet-value">
                        <span class="bet-outcome ${t.outcomeType}">${t.outcome || '-'}</span>
                        <span class="bet-price">(${t.price.toFixed(2)})</span>
                    </div>
                </div>
                <div class="market-info">
                    <div class="market-label">Market</div>
                    <a href="https://polymarket.com/market/${t.slug}" target="_blank" class="market-title market-link">${t.market}</a>
                </div>
                <div class="amount-info">
                    <div class="amount-label">Amount</div>
                    <div class="amount-value">$${t.amount.toLocaleString()}</div>
                </div>
                <div class="time-info">
                    <div class="time-label">Time</div>
                    <div class="time-value">${t.time}</div>
                </div>`;
            // start hidden for fade‑in
            card.classList.add('animate-in');
            list.insertBefore(card, list.firstChild);
        }
    }

    // Trim to max 10 cards (remove oldest from bottom)
    while (list.children.length > 10) {
        const last = list.lastChild;
        last.style.opacity = '0';
        setTimeout(() => { if (last.parentNode) last.parentNode.removeChild(last); }, 300);
    }

    // Update prevFilteredIds for diff checks
    prevFilteredIds = filtered.map(t => t.id);
}

function copyToClipboard(text) {
    if (!text) return;
    navigator.clipboard.writeText(text).then(() => {
        const fb = document.createElement('div');
        fb.className = 'copy-feedback show';
        fb.textContent = 'Address copied!';
        document.body.appendChild(fb);
        setTimeout(() => { fb.classList.remove('show'); setTimeout(() => fb.remove(), 300); }, 2000);
    });
}

function startClock() {
    const update = () => {
        const d = new Date();
        document.getElementById('current-time').textContent = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')}`;
    };
    update();
    setInterval(update, 1000);
}

function startUptime() {
    const update = () => {
        const e = Date.now() - startTime;
        const h = Math.floor(e / 3600000);
        const m = Math.floor((e % 3600000) / 60000);
        document.getElementById('uptime').textContent = `${h}h ${m}m`;
    };
    update();
    setInterval(update, 60000);
}

function setupFilters() {
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const f = btn.dataset.filter;
            if (f === 'all' || f === 'buy' || f === 'sell') {
                currentFilter.type = f;
                document.querySelectorAll('.filter-btn[data-filter="all"], .filter-btn[data-filter="buy"], .filter-btn[data-filter="sell"]').forEach(b => b.classList.remove('active'));
            } else {
                currentFilter.amount = parseInt(f);
                document.querySelectorAll('.filter-amount').forEach(b => b.classList.remove('active'));
            }
            btn.classList.add('active');
            renderTrades(true); // force re‑render on filter change
        });
    });
}

function setupSearch() {
    const input = document.querySelector('.search-bar input');
    input.addEventListener('input', e => { searchQuery = e.target.value.trim(); renderTrades(true); });
    input.addEventListener('keydown', e => { if (e.key === 'Escape') { input.value = ''; searchQuery = ''; renderTrades(true); } });
}

function setupThemeToggle() {
    const btn = document.getElementById('theme-toggle');
    btn.addEventListener('click', () => {
        isDarkMode = !isDarkMode;
        document.body.classList.toggle('dark-mode');
        localStorage.setItem('darkMode', isDarkMode);
        btn.innerHTML = isDarkMode ?
            '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line></svg>' :
            '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>';
    });
    // initial icon
    btn.innerHTML = isDarkMode ?
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line></svg>' :
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>';
}

document.addEventListener('DOMContentLoaded', init);
