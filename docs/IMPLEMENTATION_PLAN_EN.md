# Forex RSI Divergence Telegram Bot — Implementation Plan

## Goal
Build a Python Telegram bot that monitors selected forex symbols in real-time across various timeframes, identifies regular and hidden RSI divergences between price action and the RSI indicator, and sends automated alert notifications to Telegram.

## Prerequisites

- **Python 3.10+** installed
- **Telegram Bot Token** obtained from @BotFather
- **Chat ID** for recipient
- Active internet connection (for `yfinance` data fetching)

## System Architecture

```mermaid
graph TD
    A["yfinance / MT5"] -->|OHLC Data| B["Data Fetcher"]
    B --> C["RSI Calculator"]
    C --> D["Divergence Detector"]
    D -->|Signal Found| E["Telegram Bot"]
    E -->|Alert Message| F["User"]
    F -->|Commands| E
    E -->|Config| G["Settings Manager"]
    G -->|Symbols & Timeframes| B
```

## Project Structure

```
trade-observetory-bot/
├── config.py              # Main configuration (token, chat_id, defaults)
├── main.py                # Entry point
├── bot/
│   ├── __init__.py
│   ├── handlers.py        # Telegram command handlers (start, panel, settings, scan)
│   └── keyboards.py       # Interactive inline keyboards
├── data/
│   ├── __init__.py
│   ├── mt5_fetcher.py     # OHLC data fetcher (yfinance + MT5 fallback)
│   └── settings_storage.py # Persistent user settings (JSON)
├── analysis/
│   ├── __init__.py
│   ├── rsi.py             # RSI calculation
│   └── divergence.py      # Regular & hidden divergence detection with confidence scoring
├── scheduler/
│   ├── __init__.py
│   └── scanner.py         # Periodic symbol scanner
├── docs/
│   ├── SETUP_GUIDE_EN.md
│   ├── DIVERGENCE_MECHANISM_EN.md
│   └── IMPLEMENTATION_PLAN_EN.md
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env                   # Environment variables (not tracked in git)
└── README_EN.md
```

---

## Components

### Component 1: Configuration & Settings

#### [`config.py`](../config.py)
- Default Forex Symbols: `NZDJPY`, `EURUSD`, `GBPCHF`, `AUDCAD`, `EURGBP`, `XAUUSD`, `COPPER`
- Available Timeframes: `M5`, `M15`, `M30`, `H1`, `H4`, `D1`
- Default Timeframes: `M15`, `H1`
- Divergence Type Options: `regular` (Regular), `hidden` (Hidden)
- Default Divergence Type: `regular`
- Confidence Threshold: `50%` (`MIN_DIVERGENCE_CONFIDENCE = 50`)
- RSI Period: 14 (`RSI_PERIOD = 14`)
- Candle Count for Analysis: 120 (`CANDLE_COUNT = 120`)
- Scan Frequency: 60 seconds (`SCAN_INTERVAL_SECONDS = 60`)
- yfinance Symbol Mappings (with fallback for commodities like Gold & Copper)

#### [`.env`](../.env) (Sample)
```env
TELEGRAM_BOT_TOKEN=YOUR_BOT_TOKEN_HERE
TELEGRAM_CHAT_ID=YOUR_CHAT_ID_HERE
DATA_SOURCE=yfinance
```

---

### Component 2: Data Fetching

#### [`data/mt5_fetcher.py`](../data/mt5_fetcher.py)
- `fetch_ohlc(symbol, timeframe, count)` — Fetches OHLC historical data as pandas DataFrame
- Supports **yfinance** (cross-platform) and **MetaTrader 5** (Windows only)
- **Ticker Fallback System** for commodities:
  - XAUUSD: `GC=F` → `GLD`
  - COPPER: `HG=F` → `CPER` → `COPX`
- Standardized columns: `time`, `open`, `high`, `low`, `close`, `volume`
- Error handling for data fetch failures

#### [`data/settings_storage.py`](../data/settings_storage.py)
- Persistent user settings storage using JSON (`user_settings.json`)
- Stores: symbols, timeframes, divergence types, custom symbols, auto scan state

---

### Component 3: Technical Analysis

#### [`analysis/rsi.py`](../analysis/rsi.py)
- `calculate_rsi(df, period=14)` — Calculates RSI using Wilder's EMA algorithm
- Adds `rsi` column to DataFrame

#### [`analysis/divergence.py`](../analysis/divergence.py)
- `find_peaks(series, order=5)` — Detects local maxima using `scipy.signal.argrelextrema`
- `find_troughs(series, order=5)` — Detects local minima
- 4 Divergence Types:

| Type | Function | Price Condition | RSI Condition | Signal |
|------|----------|-----------------|---------------|--------|
| Regular Bullish | `detect_regular_bullish()` | Lower Low | Higher Low | Bullish Reversal |
| Regular Bearish | `detect_regular_bearish()` | Higher High | Lower High | Bearish Reversal |
| Hidden Bullish | `detect_hidden_bullish()` | Higher Low | Lower Low | Bullish Continuation |
| Hidden Bearish | `detect_hidden_bearish()` | Lower High | Higher High | Bearish Continuation |

- **Confidence Scoring System**: Evaluates divergence strength (0-100%) based on RSI extremity, RSI gap, price change %, and recency.
- `scan_all_divergences(df)` — Runs all detection checks and returns list of divergence instances.

---

### Component 4: Interactive Telegram Bot

#### [`bot/keyboards.py`](../bot/keyboards.py)
- `main_menu_keyboard()` — Main menu: [🔍 Scan Now] [📊 Status] [⚙️ Settings]
- `symbols_keyboard(selected)` — Symbol selection list with checkboxes (✅/◻️)
- `timeframes_keyboard(selected)` — Timeframe selection list with checkboxes
- `divergence_types_keyboard(selected)` — Divergence type selection (Regular / Hidden)
- `settings_keyboard()` — Settings menu navigation
- `custom_symbols_keyboard()` — Management interface for custom symbols

#### [`bot/handlers.py`](../bot/handlers.py)
- `/start` — Welcome message & main panel
- `/panel` or `/menu` — Display main panel without resetting active settings
- `/settings` — Display active configuration
- `/scan` — Trigger instant scan across selected pairs & timeframes
- `/status` — Display scanner state and statistics
- Inline button callback handlers
- Custom symbol addition/deletion handlers
- Persistent settings synchronization

---

### Component 5: Periodic Scanner

#### [`scheduler/scanner.py`](../scheduler/scanner.py)
- `DivergenceScanner` class:
  - `start()` — Starts background periodic scan via `asyncio` task
  - `stop()` — Stops scanner loop
  - `scan_once(symbols, timeframes, divergence_types)` — Executes single scan cycle
- Divergence type filter (regular / hidden)
- Confidence score filter (drops < 50%)
- Stale signal filter (drops signals older than allowed candle depth per timeframe)
- Duplicate prevention (60-minute cooldown per unique signal)
- Comprehensive logging

---

### Component 6: Deployment

#### [`Dockerfile`](../Dockerfile)
- Python 3.12 slim image
- Dependency installation and source copying

#### [`docker-compose.yml`](../docker-compose.yml)
- `forex-bot` container service with `restart: always`
- Persistent log directory volume
- Environment file injection (`.env`)

---

## Signal Message Format

```
🔔 Divergence Found!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 Symbol: EURUSD
⏰ Timeframe: 1 Hour (H1)
🟢 Type: Regular Bullish Divergence
🎯 Confidence: 72.5% 💪 Strong

💰 Price:
  • Point 1: 1.08500 (candle 80)
  • Point 2: 1.08200 (candle 105) ↓ Lower Low

📉 RSI:
  • Point 1: 28.5 (candle 80)
  • Point 2: 35.2 (candle 105) ↑ Higher Low

🟢 Bullish Reversal Signal
🕐 Time: 2026-08-04 15:30:00
```

---

## Verification Plan

### Automated Verification
```bash
# Test RSI calculation
python -c "from analysis.rsi import calculate_rsi; print('RSI OK')"

# Test divergence detection logic
python -c "from analysis.divergence import scan_all_divergences; print('Divergence OK')"
```

### Manual Testing Procedure
1. Launch bot and issue `/start` command in Telegram.
2. Configure active symbols and timeframes via settings inline keyboard.
3. Toggle divergence filter options (Regular / Hidden).
4. Run instant scan (`/scan`) and verify output payload.
5. Enable automated scanning and observe signal delivery.
6. Issue `/panel` to ensure settings persistence across menu re-openings.
