# 📖 Complete Setup Guide — Forex RSI Divergence Bot

---

## Step 1: Create a Telegram Bot via BotFather

1. Search for **@BotFather** in Telegram
2. Tap **Start**
3. Send: `/newbot`
4. Choose a **name** for your bot (e.g., `Forex Divergence Bot`)
5. Choose a **username** (must end with `bot`, e.g., `my_forex_div_bot`)
6. BotFather will give you a **token**, like:

```
7123456789:AAHfiqksKZ8WmR2zMqEhVbLpLsG3456abcd
```

> ⚠️ **Important:** Save this token! You'll need it later.

---

## Step 2: Get Your Telegram Chat ID

1. Search for **@userinfobot** in Telegram
2. Tap **Start**
3. The number next to `Id` is your Chat ID:

```
Id: 123456789
```

> 💡 **Tip:** To send signals to a **group or channel**:
> 1. Add the bot to the group/channel
> 2. Make the bot an **admin**
> 3. The group Chat ID is usually a negative number like `-1001234567890`

---

## Step 3: Configure `.env`

Open the `.env` file in the project root and set your values:

```env
# ===== Telegram Bot Settings =====
TELEGRAM_BOT_TOKEN=7123456789:AAHfiqksKZ8WmR2zMqEhVbLpLsG3456abcd
TELEGRAM_CHAT_ID=123456789

# ===== Data Source =====
DATA_SOURCE=yfinance
```

> 🔴 **Warning:** Never upload the `.env` file to GitHub or any public location! The bot token is secret.

---

## Step 4: Run Locally (Testing)

### Prerequisites
- Python 3.10 or higher

### Commands

```bash
# 1. Go to project directory
cd trade-observetory-bot

# 2. Create virtual environment
python3 -m venv venv

# 3. Activate virtual environment
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate         # Windows

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run the bot
python main.py
```

If everything works, you'll see:

```
2026-08-04 15:30:00 │ INFO │ __main__ │ 📊 Data source: yfinance
2026-08-04 15:30:00 │ INFO │ __main__ │ ✅ yfinance is installed and ready.
2026-08-04 15:30:01 │ INFO │ __main__ │ 🤖 Starting Telegram bot...
2026-08-04 15:30:01 │ INFO │ __main__ │ ✅ Bot is ready! Send /start in Telegram.
```

Now go to Telegram and send `/start` to your bot! 🎉

---

## Step 5: Using the Bot in Telegram

### Main Commands

| Command | Purpose |
|---------|---------|
| `/start` | Welcome message & main menu |
| `/panel` or `/menu` | Show main panel (without resetting settings) |
| `/settings` | Current settings |
| `/scan` | Instant scan of all selected symbols |
| `/status` | Bot status (active/inactive) |
| `/cancel` | Cancel current operation |

### Settings Menu ⚙️

Tap **⚙️ Settings** from the main menu:

```
📈 Select Symbols        → Toggle symbols on/off (✅/◻️)
⏰ Select Timeframes     → Choose M5, M15, H1, H4, D1
🔮 Divergence Type       → Regular / Hidden / Both
➕ Add Custom Symbol     → Type any symbol (e.g., EURCHF)
➖ Remove Custom Symbol  → Remove added symbols
▶️ Start Auto Scan       → Bot scans every 60 seconds
⏹ Stop Auto Scan        → Stop scanning
```

### Sample Signal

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

## Step 6: Deploy 24/7 on a Linux Server

### Method 1: Docker 🐳 (Recommended)

#### Prerequisites
- Linux server (Ubuntu, Debian, CentOS, ...)
- Docker and Docker Compose installed

#### Install Docker (if not installed)

```bash
# Ubuntu / Debian
sudo apt update
sudo apt install -y docker.io docker-compose-plugin

# Enable Docker
sudo systemctl enable docker
sudo systemctl start docker

# Add user to docker group (to run without sudo)
sudo usermod -aG docker $USER
newgrp docker
```

#### Clone & Deploy

```bash
# Clone from GitHub
git clone https://github.com/ArianFR/trade-observetory-bot.git
cd trade-observetory-bot

# Configure .env
nano .env
# Enter your token and Chat ID, save (Ctrl+O, Enter, Ctrl+X)

# Build and run
docker compose up -d --build

# Check status
docker compose ps

# View live logs
docker compose logs -f

# Stop
docker compose down

# Restart
docker compose restart
```

> 💡 With `restart: always` in docker-compose, the bot auto-restarts even after server reboot!

#### Update the Bot

```bash
cd ~/trade-observetory-bot
git pull
docker compose up -d --build
```

---

### Method 2: systemd Service (without Docker)

```bash
# 1. Install Python
sudo apt update
sudo apt install -y python3 python3-venv python3-pip

# 2. Clone and setup
git clone https://github.com/ArianFR/trade-observetory-bot.git
cd trade-observetory-bot
python3 -m venv venv
./venv/bin/pip install -r requirements.txt

# 3. Configure .env
nano .env

# 4. Test run
./venv/bin/python main.py
# Ctrl+C to stop
```

#### Create systemd Service

```bash
sudo nano /etc/systemd/system/forex-bot.service
```

Paste this content (adjust paths):

```ini
[Unit]
Description=Forex RSI Divergence Telegram Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/home/your_username/trade-observetory-bot
ExecStart=/home/your_username/trade-observetory-bot/venv/bin/python main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable forex-bot
sudo systemctl start forex-bot

# Check status
sudo systemctl status forex-bot

# View logs
journalctl -u forex-bot -f

# Restart
sudo systemctl restart forex-bot

# Stop
sudo systemctl stop forex-bot
```

---

## 🔧 Advanced Configuration

All settings can be modified in [`config.py`](../config.py):

| Setting | Default | Description |
|---------|:-------:|-------------|
| `RSI_PERIOD` | `14` | RSI calculation period |
| `CANDLE_COUNT` | `120` | Number of candles to analyze |
| `PIVOT_ORDER` | `5` | Pivot detection sensitivity (higher = fewer pivots) |
| `MAX_PIVOT_LOOKBACK` | `3` | Number of recent pivots to compare |
| `SCAN_INTERVAL_SECONDS` | `60` | Auto-scan interval (seconds) |
| `SIGNAL_COOLDOWN_MINUTES` | `60` | Minimum gap between duplicate signals (minutes) |
| `MIN_DIVERGENCE_CONFIDENCE` | `50` | Minimum confidence % to display a signal |

---

## ❓ Troubleshooting

| Problem | Solution |
|---------|----------|
| `TELEGRAM_BOT_TOKEN not set!` | Check your `.env` file, enter the correct token |
| `yfinance not installed!` | Run `pip install yfinance` |
| `No data received` | Check server internet, or symbol doesn't exist in yfinance |
| Bot not responding | Make sure you sent `/start` and bot is running (`docker compose ps`) |
| No duplicate signals | 60-minute cooldown is active — reduce `SIGNAL_COOLDOWN_MINUTES` |
| Weak signals filtered | Lower `MIN_DIVERGENCE_CONFIDENCE` in config.py (default: 50) |
