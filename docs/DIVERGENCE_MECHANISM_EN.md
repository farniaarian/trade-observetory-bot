# 🔬 RSI Divergence Detection Mechanism — Technical Guide

---

## Step 1: Data Fetching

For each symbol and timeframe, the **last 120 candles** (`CANDLE_COUNT = 120`) are fetched using `yfinance`.

Example: `EURUSD` on `M15` timeframe → 120 candles of 15 minutes each (≈ last 30 hours)

Each candle contains: `open`, `high`, `low`, `close`, `volume`

📎 Code reference: [mt5_fetcher.py](../data/mt5_fetcher.py)

---

## Step 2: RSI Calculation (Period 14)

The **Wilder RSI** formula is executed on the `close` price column:

```
delta = close[i] - close[i-1]         # Price change per candle
gain  = max(delta, 0)                  # Gains
loss  = max(-delta, 0)                 # Losses

avg_gain = EMA(gain, period=14)        # Exponential Moving Average of gains
avg_loss = EMA(loss, period=14)        # Exponential Moving Average of losses

RS  = avg_gain / avg_loss
RSI = 100 - (100 / (1 + RS))
```

Output: A `rsi` column is added to the DataFrame (values ranging from 0 to 100).

📎 Code reference: [rsi.py](../analysis/rsi.py)

---

## Step 3: Pivot Detection (Peaks & Troughs)

The `argrelextrema` function from **SciPy** is used to locate local extrema:

```python
from scipy.signal import argrelextrema

peaks   = argrelextrema(price, np.greater_equal, order=5)  # Local maxima (peaks)
troughs = argrelextrema(price, np.less_equal,    order=5)  # Local minima (troughs)
```

### Sensitivity Parameter: `order = 5`

This means each candidate point must be strictly higher (peak) or lower (trough) than **5 candles before** and **5 candles after** it to qualify as a pivot.

```
Example: order=5 on 120 candles

Candle Index:  1  2  3  4  5  [6]  7  8  9  10  11
Price:         ↗  ↗  ↗  ↗  ↗  🔺  ↘  ↘  ↘  ↘   ↘
                              ↑
                        This is a peak
                 (higher than 5 candles before & after)
```

> [!NOTE]
> Larger `order` value = Fewer, stronger pivots  
> Smaller `order` value = More, sensitive pivots

📎 Code reference: [divergence.py](../analysis/divergence.py)

---

## Step 4: Pivot Comparison for Divergence

Only the **last 3 pivots** (`MAX_PIVOT_LOOKBACK = 3`) are evaluated.

Each pair of consecutive pivots (Point A = older, Point B = newer) is compared:

### 4 Divergence Types:

```mermaid
graph TD
    subgraph Regular["Regular Divergence — Reversal Signals"]
        RB["🟢 Regular Bullish<br/>Price: Lower Low ↓<br/>RSI: Higher Low ↑<br/>→ Bullish Reversal"]
        RBR["🔴 Regular Bearish<br/>Price: Higher High ↑<br/>RSI: Lower High ↓<br/>→ Bearish Reversal"]
    end
    subgraph Hidden["Hidden Divergence — Continuation Signals"]
        HB["🟢 Hidden Bullish<br/>Price: Higher Low ↑<br/>RSI: Lower Low ↓<br/>→ Continuation Up"]
        HBR["🔴 Hidden Bearish<br/>Price: Lower High ↓<br/>RSI: Higher High ↑<br/>→ Continuation Down"]
    end
```

### Numerical Example — Regular Bullish:

```
            Point A (Candle 80)       Point B (Candle 105)
            ───────────────────       ────────────────────
Price:      1.0850                    1.0820  ← Lower Low ↓
RSI:        28.5                      32.1    ← Higher Low ↑
```

- Price B < Price A (formed a lower low)
- RSI B > RSI A (formed a higher low)
- **Result:** Regular Bullish Divergence → Potential Bullish Reversal

### Code Conditions:

| Type | Price Condition | RSI Condition | Function |
|------|-----------------|---------------|----------|
| Regular Bullish | `price_b < price_a` | `rsi_b > rsi_a` | `detect_regular_bullish` |
| Regular Bearish | `price_b > price_a` | `rsi_b < rsi_a` | `detect_regular_bearish` |
| Hidden Bullish | `price_b > price_a` | `rsi_b < rsi_a` | `detect_hidden_bullish` |
| Hidden Bearish | `price_b < price_a` | `rsi_b > rsi_a` | `detect_hidden_bearish` |

---

## Step 5: Confidence Scoring & Filtering

### 5.1 Confidence Score (0-100%)

Each identified divergence is assigned a score based on 4 weighted criteria:

1. **RSI Extremity (30%)**: Proximity to oversold (30) or overbought (70) levels.
2. **RSI Gap Magnitude (25%)**: Larger difference between RSI at Point A and Point B.
3. **Price Difference % (20%)**: Relative price movement percentage between Point A and Point B.
4. **Signal Recency (25%)**: Proximity of Point B to the latest candle.

> Signals with **confidence < 50%** are automatically filtered out!

### 5.2 Divergence Type Filter
User can select: `regular`, `hidden`, or both.  
Default: **`regular`**

### 5.3 Stale Signal Filter
If Point B occurred too far in the past, the signal is discarded:

| Timeframe | Point B Max Candle Age | Approx Time Window |
|-----------|------------------------|--------------------|
| M5 | 20 candles | ≈ 1.5 hours |
| M15 | 16 candles | ≈ 4 hours |
| H1 | 8 candles | ≈ 8 hours |
| H4 | 6 candles | ≈ 24 hours |

### 5.4 Cooldown Filter
Each unique signal (Symbol + Timeframe + Type + Point B Index) is sent at most **once per 60 minutes**.

📎 Code reference: [scanner.py](../scheduler/scanner.py)

---

## Complete Pipeline Summary

```mermaid
flowchart LR
    A["📥 Fetch 120 Candles<br/>yfinance"] --> B["📈 Calculate RSI(14)<br/>Wilder EMA"]
    B --> C["🔍 Detect Pivots<br/>SciPy argrelextrema<br/>order=5"]
    C --> D["⚖️ Compare Pivots<br/>Last 3 pivots"]
    D --> E{"Divergence<br/>Found?"}
    E -- Yes --> F["🎯 Calculate Confidence<br/>Filter < 50%"]
    F --> G["🔮 Filter Type<br/>regular/hidden"]
    G --> H["⏳ Filter Recency<br/>Drop stale signals"]
    H --> I["🔁 Cooldown Check<br/>60 min window"]
    I --> J["📨 Send Alert<br/>Telegram"]
    E -- No --> K["⏭️ Next Symbol"]
```

---

## Key Parameters

| Parameter | Default Value | File | Description |
|-----------|:-------------:|------|-------------|
| `RSI_PERIOD` | 14 | config.py | RSI period |
| `CANDLE_COUNT` | 120 | config.py | Total candles analyzed |
| `PIVOT_ORDER` | 5 | config.py | Sensitivity order for local extrema |
| `MAX_PIVOT_LOOKBACK` | 3 | config.py | Maximum recent pivots checked |
| `MIN_DIVERGENCE_CONFIDENCE` | 50 | config.py | Minimum confidence score threshold (%) |
| `SCAN_INTERVAL_SECONDS` | 60 | config.py | Periodic scan frequency (seconds) |
| `SIGNAL_COOLDOWN_MINUTES` | 60 | config.py | Duplicate alert cooldown (minutes) |
