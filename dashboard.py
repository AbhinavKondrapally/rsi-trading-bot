import json
from datetime import datetime, timedelta

import pandas as pd
from flask import Flask, jsonify, render_template_string
import alpaca_trade_api as tradeapi

import config

app = Flask(__name__)

api = tradeapi.REST(
    config.ALPACA_API_KEY,
    config.ALPACA_SECRET_KEY,
    config.BASE_URL,
    api_version="v2",
)

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RSI Terminal</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;600;700&family=Outfit:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-void: #06080c;
            --bg-surface: #0c1018;
            --bg-elevated: #111822;
            --bg-hover: #162030;
            --border-dim: #1a2235;
            --border-mid: #243050;
            --text-primary: #e8ecf4;
            --text-secondary: #6a7a94;
            --text-tertiary: #3d4e66;
            --accent-cyan: #00e5ff;
            --accent-cyan-dim: rgba(0,229,255,0.08);
            --accent-cyan-glow: rgba(0,229,255,0.25);
            --accent-green: #00ff9d;
            --accent-green-dim: rgba(0,255,157,0.08);
            --accent-green-glow: rgba(0,255,157,0.3);
            --accent-red: #ff3b5c;
            --accent-red-dim: rgba(255,59,92,0.08);
            --accent-red-glow: rgba(255,59,92,0.3);
            --accent-amber: #ffb800;
            --accent-amber-dim: rgba(255,184,0,0.08);
            --mono: 'JetBrains Mono', monospace;
            --sans: 'Outfit', sans-serif;
        }

        *, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: var(--mono);
            background: var(--bg-void);
            color: var(--text-primary);
            min-height: 100vh;
            overflow-x: hidden;
        }

        /* Scanline overlay */
        body::before {
            content: '';
            position: fixed;
            inset: 0;
            background: repeating-linear-gradient(
                0deg,
                transparent,
                transparent 2px,
                rgba(0,0,0,0.03) 2px,
                rgba(0,0,0,0.03) 4px
            );
            pointer-events: none;
            z-index: 9999;
        }

        /* Ambient glow */
        body::after {
            content: '';
            position: fixed;
            top: -40%;
            left: -20%;
            width: 140%;
            height: 80%;
            background: radial-gradient(ellipse at 30% 50%, rgba(0,229,255,0.03) 0%, transparent 60%),
                        radial-gradient(ellipse at 70% 30%, rgba(0,255,157,0.02) 0%, transparent 50%);
            pointer-events: none;
            z-index: -1;
        }

        .shell {
            max-width: 1480px;
            margin: 0 auto;
            padding: 32px 40px;
        }

        /* ─── HEADER ─── */
        .header {
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            padding-bottom: 28px;
            margin-bottom: 32px;
            border-bottom: 1px solid var(--border-dim);
            position: relative;
        }
        .header::after {
            content: '';
            position: absolute;
            bottom: -1px;
            left: 0;
            width: 120px;
            height: 1px;
            background: var(--accent-cyan);
            box-shadow: 0 0 12px var(--accent-cyan-glow);
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 16px;
        }
        .brand-icon {
            width: 40px;
            height: 40px;
            border: 1.5px solid var(--accent-cyan);
            border-radius: 8px;
            display: grid;
            place-items: center;
            position: relative;
            box-shadow: 0 0 20px var(--accent-cyan-dim), inset 0 0 12px var(--accent-cyan-dim);
        }
        .brand-icon svg {
            width: 20px;
            height: 20px;
        }
        .brand-title {
            font-family: var(--sans);
            font-size: 22px;
            font-weight: 700;
            letter-spacing: -0.5px;
            color: var(--text-primary);
        }
        .brand-sub {
            font-size: 11px;
            color: var(--text-tertiary);
            letter-spacing: 2px;
            text-transform: uppercase;
            margin-top: 2px;
        }

        .header-right {
            display: flex;
            align-items: center;
            gap: 24px;
        }
        .market-badge {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 6px 14px;
            border-radius: 6px;
            border: 1px solid var(--border-dim);
            background: var(--bg-surface);
            font-size: 11px;
            letter-spacing: 1px;
            text-transform: uppercase;
        }
        .pulse-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            position: relative;
        }
        .pulse-dot::after {
            content: '';
            position: absolute;
            inset: -3px;
            border-radius: 50%;
            animation: pulse 2s ease-in-out infinite;
        }
        .pulse-dot.open { background: var(--accent-green); }
        .pulse-dot.open::after { background: var(--accent-green); }
        .pulse-dot.closed { background: var(--accent-red); }
        .pulse-dot.closed::after { background: var(--accent-red); }
        @keyframes pulse {
            0%, 100% { opacity: 0; transform: scale(1); }
            50% { opacity: 0.4; transform: scale(2.2); }
        }

        .clock-display {
            font-size: 11px;
            color: var(--text-tertiary);
            font-variant-numeric: tabular-nums;
        }

        /* ─── METRIC STRIP ─── */
        .metric-strip {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 1px;
            background: var(--border-dim);
            border-radius: 10px;
            overflow: hidden;
            margin-bottom: 32px;
        }
        .metric {
            background: var(--bg-surface);
            padding: 24px 28px;
            position: relative;
            transition: background 0.2s;
        }
        .metric:hover { background: var(--bg-elevated); }
        .metric:first-child { border-radius: 10px 0 0 10px; }
        .metric:last-child { border-radius: 0 10px 10px 0; }
        .metric-label {
            font-size: 10px;
            letter-spacing: 2px;
            text-transform: uppercase;
            color: var(--text-tertiary);
            margin-bottom: 10px;
        }
        .metric-value {
            font-family: var(--sans);
            font-size: 30px;
            font-weight: 700;
            letter-spacing: -1px;
            color: var(--text-primary);
            line-height: 1;
        }
        .metric-value.positive { color: var(--accent-green); }
        .metric-value.negative { color: var(--accent-red); }
        .metric-change {
            display: inline-block;
            margin-top: 8px;
            font-size: 11px;
            padding: 2px 8px;
            border-radius: 4px;
        }
        .metric-change.up { background: var(--accent-green-dim); color: var(--accent-green); }
        .metric-change.down { background: var(--accent-red-dim); color: var(--accent-red); }

        /* ─── SECTIONS ─── */
        .section {
            margin-bottom: 36px;
        }
        .section-header {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 16px;
        }
        .section-line {
            width: 3px;
            height: 16px;
            border-radius: 2px;
            background: var(--accent-cyan);
            box-shadow: 0 0 8px var(--accent-cyan-glow);
        }
        .section-title {
            font-family: var(--sans);
            font-size: 15px;
            font-weight: 600;
            letter-spacing: 0.5px;
            color: var(--text-primary);
        }
        .section-count {
            font-size: 11px;
            color: var(--text-tertiary);
            margin-left: auto;
        }

        /* ─── RSI GRID ─── */
        .rsi-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
            gap: 8px;
        }
        .rsi-card {
            background: var(--bg-surface);
            border: 1px solid var(--border-dim);
            border-radius: 8px;
            padding: 16px 18px;
            display: flex;
            flex-direction: column;
            gap: 12px;
            transition: all 0.2s;
            position: relative;
            overflow: hidden;
        }
        .rsi-card:hover {
            border-color: var(--border-mid);
            background: var(--bg-elevated);
            transform: translateY(-1px);
        }
        .rsi-card.signal-buy {
            border-color: rgba(0,255,157,0.2);
        }
        .rsi-card.signal-buy::before {
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 2px;
            background: var(--accent-green);
            box-shadow: 0 0 12px var(--accent-green-glow);
        }
        .rsi-card.signal-sell {
            border-color: rgba(255,59,92,0.2);
        }
        .rsi-card.signal-sell::before {
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 2px;
            background: var(--accent-red);
            box-shadow: 0 0 12px var(--accent-red-glow);
        }

        .rsi-card-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .rsi-symbol {
            font-weight: 600;
            font-size: 14px;
            color: var(--text-primary);
        }
        .rsi-signal-tag {
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 1.5px;
            text-transform: uppercase;
            padding: 3px 8px;
            border-radius: 4px;
        }
        .tag-buy { background: var(--accent-green-dim); color: var(--accent-green); }
        .tag-sell { background: var(--accent-red-dim); color: var(--accent-red); }
        .tag-hold { background: transparent; color: var(--text-tertiary); }

        .rsi-price {
            font-size: 20px;
            font-family: var(--sans);
            font-weight: 600;
            color: var(--text-primary);
            letter-spacing: -0.5px;
        }

        .rsi-gauge {
            position: relative;
            height: 6px;
            background: var(--bg-void);
            border-radius: 3px;
            overflow: visible;
        }
        .rsi-gauge-fill {
            height: 100%;
            border-radius: 3px;
            transition: width 0.6s cubic-bezier(0.16, 1, 0.3, 1);
            position: relative;
        }
        .rsi-gauge-fill.oversold { background: var(--accent-green); box-shadow: 0 0 8px var(--accent-green-glow); }
        .rsi-gauge-fill.overbought { background: var(--accent-red); box-shadow: 0 0 8px var(--accent-red-glow); }
        .rsi-gauge-fill.neutral { background: var(--text-tertiary); }

        .rsi-gauge-markers {
            position: absolute;
            inset: 0;
            pointer-events: none;
        }
        .rsi-gauge-marker {
            position: absolute;
            top: -3px;
            bottom: -3px;
            width: 1px;
            background: var(--border-mid);
        }
        .rsi-gauge-marker.at-30 { left: 30%; }
        .rsi-gauge-marker.at-70 { left: 70%; }

        .rsi-bottom {
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .rsi-val {
            font-size: 12px;
            font-weight: 600;
        }
        .rsi-val.oversold { color: var(--accent-green); }
        .rsi-val.overbought { color: var(--accent-red); }
        .rsi-val.neutral { color: var(--text-tertiary); }
        .rsi-label {
            font-size: 10px;
            color: var(--text-tertiary);
            letter-spacing: 1px;
            text-transform: uppercase;
        }

        /* ─── TABLES ─── */
        .table-wrap {
            background: var(--bg-surface);
            border: 1px solid var(--border-dim);
            border-radius: 10px;
            overflow: hidden;
        }
        table {
            width: 100%;
            border-collapse: collapse;
        }
        th {
            text-align: left;
            padding: 14px 20px;
            font-size: 10px;
            letter-spacing: 1.5px;
            text-transform: uppercase;
            color: var(--text-tertiary);
            background: var(--bg-elevated);
            border-bottom: 1px solid var(--border-dim);
            font-weight: 500;
        }
        td {
            padding: 14px 20px;
            font-size: 13px;
            border-bottom: 1px solid rgba(26,34,53,0.5);
            color: var(--text-secondary);
            font-variant-numeric: tabular-nums;
        }
        tr:last-child td { border-bottom: none; }
        tr:hover td { background: var(--bg-hover); }

        .sym-cell {
            font-weight: 600;
            color: var(--text-primary);
        }
        .positive { color: var(--accent-green); }
        .negative { color: var(--accent-red); }

        .side-tag {
            display: inline-block;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1px;
            padding: 3px 10px;
            border-radius: 4px;
        }
        .side-buy { background: var(--accent-green-dim); color: var(--accent-green); }
        .side-sell { background: var(--accent-red-dim); color: var(--accent-red); }

        .status-tag {
            display: inline-block;
            font-size: 10px;
            font-weight: 600;
            letter-spacing: 0.5px;
            padding: 3px 10px;
            border-radius: 4px;
        }
        .status-filled { background: var(--accent-green-dim); color: var(--accent-green); }
        .status-new, .status-pending, .status-accepted, .status-partially_filled {
            background: var(--accent-amber-dim); color: var(--accent-amber);
        }
        .status-canceled, .status-expired, .status-rejected, .status-replaced {
            background: rgba(61,78,102,0.15); color: var(--text-tertiary);
        }

        .empty-row {
            text-align: center;
            padding: 48px 20px;
            color: var(--text-tertiary);
            font-size: 13px;
            letter-spacing: 0.5px;
        }

        /* ─── REFRESH BAR ─── */
        .refresh-rail {
            position: fixed;
            top: 0; left: 0; right: 0;
            height: 2px;
            background: transparent;
            z-index: 10000;
        }
        .refresh-progress {
            height: 100%;
            background: var(--accent-cyan);
            box-shadow: 0 0 10px var(--accent-cyan-glow);
            animation: countdown 30s linear infinite;
        }
        @keyframes countdown {
            from { width: 100%; }
            to { width: 0%; }
        }

        /* ─── LOAD ANIMATION ─── */
        @keyframes fadeUp {
            from { opacity: 0; transform: translateY(12px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .animate-in {
            animation: fadeUp 0.5s ease-out both;
        }
        .delay-1 { animation-delay: 0.05s; }
        .delay-2 { animation-delay: 0.1s; }
        .delay-3 { animation-delay: 0.15s; }
        .delay-4 { animation-delay: 0.2s; }

        /* ─── RESPONSIVE ─── */
        @media (max-width: 900px) {
            .shell { padding: 20px; }
            .metric-strip { grid-template-columns: repeat(2, 1fr); }
            .rsi-grid { grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); }
            .metric-value { font-size: 24px; }
        }
        @media (max-width: 500px) {
            .metric-strip { grid-template-columns: 1fr; }
            .header { flex-direction: column; gap: 16px; align-items: flex-start; }
        }
    </style>
</head>
<body>
    <div class="refresh-rail"><div class="refresh-progress"></div></div>

    <div class="shell">
        <!-- HEADER -->
        <div class="header animate-in">
            <div class="brand">
                <div class="brand-icon">
                    <svg viewBox="0 0 24 24" fill="none" stroke="var(--accent-cyan)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline>
                        <polyline points="16 7 22 7 22 13"></polyline>
                    </svg>
                </div>
                <div>
                    <div class="brand-title">RSI Terminal</div>
                    <div class="brand-sub">Paper Trading</div>
                </div>
            </div>
            <div class="header-right">
                <div class="market-badge" id="market-badge">
                    <span class="pulse-dot closed" id="market-dot"></span>
                    <span id="market-text">Loading...</span>
                </div>
                <div class="clock-display" id="clock"></div>
            </div>
        </div>

        <!-- METRICS -->
        <div class="metric-strip animate-in delay-1">
            <div class="metric">
                <div class="metric-label">Portfolio</div>
                <div class="metric-value" id="equity">--</div>
            </div>
            <div class="metric">
                <div class="metric-label">Cash</div>
                <div class="metric-value" id="cash">--</div>
            </div>
            <div class="metric">
                <div class="metric-label">Buying Power</div>
                <div class="metric-value" id="buying-power">--</div>
            </div>
            <div class="metric">
                <div class="metric-label">Day P&L</div>
                <div class="metric-value" id="daily-pl">--</div>
            </div>
        </div>

        <!-- RSI SIGNALS -->
        <div class="section animate-in delay-2">
            <div class="section-header">
                <div class="section-line"></div>
                <div class="section-title">RSI Signals</div>
                <div class="section-count" id="rsi-count"></div>
            </div>
            <div class="rsi-grid" id="rsi-grid"></div>
        </div>

        <!-- POSITIONS -->
        <div class="section animate-in delay-3">
            <div class="section-header">
                <div class="section-line"></div>
                <div class="section-title">Open Positions</div>
                <div class="section-count" id="pos-count"></div>
            </div>
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>Symbol</th>
                            <th>Qty</th>
                            <th>Entry</th>
                            <th>Current</th>
                            <th>Value</th>
                            <th>P&L</th>
                            <th>%</th>
                        </tr>
                    </thead>
                    <tbody id="positions-table"></tbody>
                </table>
            </div>
        </div>

        <!-- TRADE HISTORY -->
        <div class="section animate-in delay-4">
            <div class="section-header">
                <div class="section-line"></div>
                <div class="section-title">Trade History</div>
                <div class="section-count" id="orders-count"></div>
            </div>
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>Time</th>
                            <th>Symbol</th>
                            <th>Side</th>
                            <th>Qty</th>
                            <th>Price</th>
                            <th>Total</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody id="orders-table"></tbody>
                </table>
            </div>
        </div>
    </div>

    <script>
        const $ = id => document.getElementById(id);

        function fmt(n) {
            return '$' + parseFloat(n).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2});
        }

        function fmtCompact(n) {
            const v = parseFloat(n);
            if (Math.abs(v) >= 1e6) return '$' + (v / 1e6).toFixed(2) + 'M';
            if (Math.abs(v) >= 1e3) return '$' + (v / 1e3).toFixed(1) + 'K';
            return fmt(n);
        }

        function rsiClass(val) {
            if (val < 30) return 'oversold';
            if (val > 70) return 'overbought';
            return 'neutral';
        }

        function rsiSignalTag(val) {
            if (val < 30) return '<span class="rsi-signal-tag tag-buy">Buy</span>';
            if (val > 70) return '<span class="rsi-signal-tag tag-sell">Sell</span>';
            return '<span class="rsi-signal-tag tag-hold">Hold</span>';
        }

        function rsiCardClass(val) {
            if (val < 30) return 'signal-buy';
            if (val > 70) return 'signal-sell';
            return '';
        }

        function updateClock() {
            $('clock').textContent = new Date().toLocaleTimeString('en-US', {
                hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false
            });
        }
        updateClock();
        setInterval(updateClock, 1000);

        async function fetchData() {
            try {
                const resp = await fetch('/api/data');
                const data = await resp.json();

                // Market status
                const dot = $('market-dot');
                const txt = $('market-text');
                if (data.market_open) {
                    dot.className = 'pulse-dot open';
                    txt.textContent = 'MARKET OPEN';
                } else {
                    dot.className = 'pulse-dot closed';
                    txt.textContent = 'CLOSED';
                }

                // Account
                const acct = data.account;
                $('equity').textContent = fmtCompact(acct.equity);
                $('cash').textContent = fmtCompact(acct.cash);
                $('buying-power').textContent = fmtCompact(acct.buying_power);

                const dailyPl = parseFloat(acct.equity) - parseFloat(acct.last_equity);
                const plEl = $('daily-pl');
                plEl.textContent = (dailyPl >= 0 ? '+' : '') + fmt(dailyPl);
                plEl.className = 'metric-value ' + (dailyPl >= 0 ? 'positive' : 'negative');

                // RSI Grid
                const grid = $('rsi-grid');
                if (data.rsi_data.length === 0) {
                    grid.innerHTML = '<div class="empty-row" style="grid-column:1/-1;padding:48px;color:var(--text-tertiary);">Market closed — waiting for data</div>';
                    $('rsi-count').textContent = '';
                } else {
                    const buys = data.rsi_data.filter(r => r.rsi < 30).length;
                    const sells = data.rsi_data.filter(r => r.rsi > 70).length;
                    let countParts = [];
                    if (buys) countParts.push(buys + ' buy');
                    if (sells) countParts.push(sells + ' sell');
                    $('rsi-count').textContent = countParts.length ? countParts.join(', ') : data.rsi_data.length + ' symbols';

                    grid.innerHTML = data.rsi_data.map(r => {
                        const cls = rsiClass(r.rsi);
                        return `
                            <div class="rsi-card ${rsiCardClass(r.rsi)}">
                                <div class="rsi-card-top">
                                    <span class="rsi-symbol">${r.symbol}</span>
                                    ${rsiSignalTag(r.rsi)}
                                </div>
                                <div class="rsi-price">${fmt(r.price)}</div>
                                <div class="rsi-gauge">
                                    <div class="rsi-gauge-markers">
                                        <div class="rsi-gauge-marker at-30"></div>
                                        <div class="rsi-gauge-marker at-70"></div>
                                    </div>
                                    <div class="rsi-gauge-fill ${cls}" style="width:${r.rsi}%"></div>
                                </div>
                                <div class="rsi-bottom">
                                    <span class="rsi-val ${cls}">${r.rsi.toFixed(1)}</span>
                                    <span class="rsi-label">RSI 14</span>
                                </div>
                            </div>
                        `;
                    }).join('');
                }

                // Positions
                const posBody = $('positions-table');
                if (data.positions.length === 0) {
                    posBody.innerHTML = '<tr><td colspan="7" class="empty-row">No open positions</td></tr>';
                    $('pos-count').textContent = '';
                } else {
                    $('pos-count').textContent = data.positions.length + ' open';
                    posBody.innerHTML = data.positions.map(p => {
                        const pl = parseFloat(p.unrealized_pl);
                        const plPct = parseFloat(p.unrealized_plpc) * 100;
                        const cls = pl >= 0 ? 'positive' : 'negative';
                        return `
                            <tr>
                                <td class="sym-cell">${p.symbol}</td>
                                <td>${p.qty}</td>
                                <td>${fmt(p.avg_entry_price)}</td>
                                <td>${fmt(p.current_price)}</td>
                                <td>${fmt(p.market_value)}</td>
                                <td class="${cls}">${(pl >= 0 ? '+' : '') + fmt(pl)}</td>
                                <td class="${cls}">${(plPct >= 0 ? '+' : '') + plPct.toFixed(2)}%</td>
                            </tr>
                        `;
                    }).join('');
                }

                // Orders
                const ordBody = $('orders-table');
                if (data.orders.length === 0) {
                    ordBody.innerHTML = '<tr><td colspan="7" class="empty-row">No trades yet</td></tr>';
                    $('orders-count').textContent = '';
                } else {
                    $('orders-count').textContent = data.orders.length + ' orders';
                    ordBody.innerHTML = data.orders.map(o => {
                        const price = o.filled_avg_price || o.limit_price || '--';
                        const total = o.filled_avg_price && o.filled_qty
                            ? fmt(parseFloat(o.filled_avg_price) * parseFloat(o.filled_qty))
                            : '--';
                        const time = new Date(o.created_at).toLocaleString('en-US', {
                            month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false
                        });
                        return `
                            <tr>
                                <td>${time}</td>
                                <td class="sym-cell">${o.symbol}</td>
                                <td><span class="side-tag side-${o.side}">${o.side.toUpperCase()}</span></td>
                                <td>${o.filled_qty || o.qty}</td>
                                <td>${price !== '--' ? fmt(price) : '--'}</td>
                                <td>${total}</td>
                                <td><span class="status-tag status-${o.status}">${o.status.toUpperCase()}</span></td>
                            </tr>
                        `;
                    }).join('');
                }

            } catch (err) {
                console.error('Fetch error:', err);
            }
        }

        fetchData();
        setInterval(fetchData, 30000);
    </script>
</body>
</html>
"""


def calculate_rsi(prices, period=config.RSI_PERIOD):
    delta = prices.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


@app.route("/")
def index():
    return render_template_string(DASHBOARD_HTML, symbols=", ".join(config.SYMBOLS))


@app.route("/api/data")
def get_data():
    # Account
    account = api.get_account()
    account_data = {
        "equity": account.equity,
        "cash": account.cash,
        "buying_power": account.buying_power,
        "last_equity": account.last_equity,
    }

    # Market status
    clock = api.get_clock()
    market_open = clock.is_open
    next_open = clock.next_open.strftime("%Y-%m-%d %H:%M %Z") if not market_open else None

    # Positions
    positions = []
    try:
        for p in api.list_positions():
            positions.append({
                "symbol": p.symbol,
                "qty": p.qty,
                "avg_entry_price": p.avg_entry_price,
                "current_price": p.current_price,
                "market_value": p.market_value,
                "unrealized_pl": p.unrealized_pl,
                "unrealized_plpc": p.unrealized_plpc,
            })
    except Exception:
        pass

    # RSI data
    rsi_data = []
    for symbol in config.SYMBOLS:
        try:
            end = datetime.now()
            start = end - timedelta(days=5)
            bars = api.get_bars(
                symbol,
                config.BAR_TIMEFRAME,
                start=start.strftime("%Y-%m-%d"),
                end=end.strftime("%Y-%m-%d"),
                limit=config.LOOKBACK_BARS,
            ).df
            if len(bars) > config.RSI_PERIOD:
                rsi = calculate_rsi(bars["close"])
                rsi_data.append({
                    "symbol": symbol,
                    "rsi": round(float(rsi.iloc[-1]), 2),
                    "price": round(float(bars["close"].iloc[-1]), 2),
                })
        except Exception:
            pass

    # Orders (last 50)
    orders = []
    try:
        for o in api.list_orders(status="all", limit=50):
            orders.append({
                "symbol": o.symbol,
                "side": o.side,
                "qty": o.qty,
                "filled_qty": o.filled_qty,
                "filled_avg_price": o.filled_avg_price,
                "limit_price": o.limit_price,
                "status": o.status,
                "created_at": o.created_at.isoformat() if o.created_at else None,
            })
    except Exception:
        pass

    return jsonify({
        "account": account_data,
        "market_open": market_open,
        "next_open": next_open,
        "positions": positions,
        "rsi_data": rsi_data,
        "orders": orders,
    })


if __name__ == "__main__":
    print("\n  RSI Terminal Dashboard")
    print("  http://localhost:5050\n")
    app.run(host="0.0.0.0", port=5050, debug=False)
