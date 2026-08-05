# 🤖 Forex RSI Divergence Detection Bot

A Telegram bot that monitors forex symbols in real-time, detects RSI divergences (regular & hidden), and sends instant alerts with confidence scoring.

## ✨ Features

- ✅ **Regular Divergence** detection (bullish & bearish)
- ✅ **Hidden Divergence** detection (bullish & bearish)
- ✅ **Confidence Scoring System** — only divergences above 50% confidence are shown
- ✅ **Interactive Telegram Menu** with inline keyboards
- ✅ Select symbols, timeframes, and **divergence type** from Telegram
- ✅ **Custom symbol management** — add/remove any symbol
- ✅ Instant scan and **automatic periodic scanning**
- ✅ Duplicate & stale signal prevention
- ✅ **Automatic ticker fallback** for commodities (Gold, Copper)
- ✅ Docker deployment with auto-restart

## 📚 Documentation

- [📖 Setup Guide](docs/SETUP_GUIDE_EN.md)
- [🔬 Divergence Detection Mechanism](docs/DIVERGENCE_MECHANISM_EN.md)
- [📋 Implementation Plan](docs/IMPLEMENTATION_PLAN_EN.md)
- [📖 راهنمای فارسی (Persian README)](README.md)

## 📋 Prerequisites

- Python 3.10+
- Telegram bot token (from [@BotFather](https://t.me/BotFather))
- Telegram Chat ID

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/ArianFR/trade-observetory-bot.git
cd trade-observetory-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure `.env`

```env
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
TELEGRAM_CHAT_ID=123456789
DATA_SOURCE=yfinance
```

### 3. Run

```bash
python main.py
```

### 4. Use in Telegram

Send `/start` to your bot in Telegram.

## 📱 Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message & main menu |
| `/panel` or `/menu` | Show main panel (without resetting settings) |
| `/settings` | Show current settings |
| `/scan` | Instant scan of all symbols |
| `/status` | Bot status (active/inactive, last scan) |
| `/cancel` | Cancel current operation |

## ⚙️ Settings Menu

- **📈 Select Symbols** — toggle symbols on/off
- **⏰ Select Timeframes** — toggle M5, M15, M30, H1, H4, D1
- **🔮 Divergence Type** — Regular / Hidden / Both
- **➕ Add Custom Symbol** — add any symbol (e.g., EURCHF)
- **➖ Remove Custom Symbol** — remove added symbols
- **▶️ Start Auto Scan** — automatic scan every 60 seconds
- **⏹ Stop Auto Scan** — stop periodic scanning

## 🎯 Confidence Scoring

Each divergence receives a confidence score (0-100%) based on 4 factors:

| Factor | Weight | Description |
|--------|:------:|-------------|
| RSI Extremity | 30% | RSI closer to overbought/oversold = stronger |
| RSI Divergence Magnitude | 25% | Larger RSI gap between points = stronger |
| Price Divergence Magnitude | 20% | Larger price change = stronger |
| Signal Recency | 25% | Point B closer to latest candle = fresher |

| Score | Label |
|:-----:|-------|
| 80%+ | 🔥 Very Strong |
| 65-79% | 💪 Strong |
| 50-64% | ✅ Medium |
| < 50% | ❌ Filtered out |

## 📊 Divergence Types

| Type | Price | RSI | Signal |
|------|-------|-----|--------|
| Regular Bullish | Lower Low | Higher Low | Bullish reversal |
| Regular Bearish | Higher High | Lower High | Bearish reversal |
| Hidden Bullish | Higher Low | Lower Low | Bullish continuation |
| Hidden Bearish | Lower High | Higher High | Bearish continuation |

## 📈 Default Symbols

`NZDJPY`, `EURUSD`, `GBPCHF`, `AUDCAD`, `EURGBP`, `XAUUSD`, `COPPER`

## ⏰ Default Timeframes

`M15`, `H1`

## 🐧 Docker Deployment (24/7)

```bash
# Clone the repo
git clone https://github.com/ArianFR/trade-observetory-bot.git
cd trade-observetory-bot

# Configure
nano .env

# Build & Run
docker compose up -d --build

# View logs
docker compose logs -f

# Stop
docker compose down

# Update
git pull && docker compose up -d --build
```

> With `restart: always` in docker-compose, the bot auto-restarts even after server reboot.

## 🏗️ Project Structure

```
trade-observetory-bot/
├── config.py              # Main configuration
├── main.py                # Entry point
├── bot/
│   ├── handlers.py        # Telegram command handlers
│   └── keyboards.py       # Interactive inline keyboards
├── data/
│   ├── mt5_fetcher.py     # OHLC data fetcher (yfinance + MT5)
│   └── settings_storage.py # Persistent user settings (JSON)
├── analysis/
│   ├── rsi.py             # RSI calculation (Wilder EMA)
│   └── divergence.py      # Divergence detection with confidence scoring
├── scheduler/
│   └── scanner.py         # Periodic scanner with filtering
├── docs/                  # Documentation
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env                   # Environment variables (not in git)
```

## 🔧 Configuration

All settings in `config.py`:

| Setting | Default | Description |
|---------|:-------:|-------------|
| `RSI_PERIOD` | `14` | RSI period |
| `CANDLE_COUNT` | `120` | Number of candles to analyze |
| `PIVOT_ORDER` | `5` | Pivot sensitivity (higher = fewer, stronger pivots) |
| `MAX_PIVOT_LOOKBACK` | `3` | Number of recent pivots to compare |
| `SCAN_INTERVAL_SECONDS` | `60` | Auto-scan interval |
| `SIGNAL_COOLDOWN_MINUTES` | `60` | Minimum gap between duplicate signals |
| `MIN_DIVERGENCE_CONFIDENCE` | `50` | Minimum confidence % to show signal |

## 📄 License

MIT
