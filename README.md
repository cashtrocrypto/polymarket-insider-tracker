# Polymarket Insider Tracker 🔥

> **Advanced on-chain analytics to identify and track high-performing wallets on Polymarket prediction markets**

Track wallets with suspicious win rates, profit patterns, and behavioral signals that may indicate insider knowledge. Get real-time alerts when they make moves.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

## 🎯 Features

### Core Analytics
- **🎲 Insider Scoring Algorithm** - Proprietary scoring (0-100+) based on win rate, profit factor, bet consistency, and timing
- **🕵️ Sybil Detection** - Identifies wallet clusters controlled by the same entity via funding analysis
- **📊 Market Categorization** - Auto-categorizes markets (politics, sports, crypto, entertainment, science)
- **⚡ Real-time Monitoring** - Watch tracked wallets and get alerted within 30 seconds of new positions

### Advanced Signals
- **Contrarian Betting** - Detects wallets that bet against consensus and win (strong insider signal)
- **High-Impact Trades** - Flags large bets on low-liquidity markets (>5% of daily volume)
- **Category Specialists** - Distinguishes domain experts from generalist insiders
- **Signal Multipliers** - Score amplification based on behavioral patterns (scores can exceed 100!)

### Alerts & Integrations
- **Discord/Slack/Telegram** - Rich notifications with wallet stats and market links
- **CLI Dashboard** - Terminal-based monitoring with live updates
- **SQLite Database** - Local persistence, no external dependencies

---

## 🚀 Quick Start

### Installation

```bash
# Clone repository
git clone https://github.com/yourusername/polymarket-insider-tracker.git
cd polymarket-insider-tracker

# Quick install (creates venv, installs deps, sets up .env)
chmod +x install.sh
./install.sh
source venv/bin/activate

# OR manual install
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your RPC URL
```

### Configuration

Edit `.env` and add:

```bash
# Required: Get free API key from Alchemy or Infura
POLYGON_RPC_URL=https://polygon-mainnet.g.alchemy.com/v2/YOUR_KEY

# Optional: Choose alert channel
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR/WEBHOOK
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK
```

Get a free Polygon RPC key: [Alchemy](https://www.alchemy.com/) | [Infura](https://infura.io/)

### Run

```bash
# Start monitoring (auto-indexes on first run)
python3 run.py

# Or use CLI for more control
python3 main.py init --days 7      # Initialize & backfill
python3 main.py leaderboard        # View top wallets
python3 main.py watch              # Start monitoring
```

---

## 📊 How It Works

### 1. Data Collection
Indexes Polymarket trades from Polygon blockchain via RPC:
- Fetches `OrderFilled` events from CTF Exchange contract
- Parses wallet addresses, market IDs, trade sizes, prices
- Stores in SQLite with advanced metrics

### 2. Wallet Analysis
Calculates performance metrics for each wallet:
- **Basic**: Win rate, profit/loss, volume, trade count
- **Advanced**: Profit factor, contrarian wins, high-impact trades
- **Categorical**: Performance breakdown by market type

### 3. Insider Scoring

**Base Score (0-100 points):**
```
Win Rate Score      (0-40 pts)  - Performance vs 50% baseline
Profit Factor Score (0-30 pts)  - Total wins / total losses
Consistency Score   (0-15 pts)  - Bet sizing patterns
Timing Score        (0-15 pts)  - Proximity to market resolution
```

**Signal Multipliers (0.7x - 2.5x):**
```
Contrarian Multiplier    (0.8x - 1.5x)  - Betting against crowd
Liquidity Impact         (1.0x - 1.4x)  - Winning big on thin markets
Market Concentration     (0.9x - 1.2x)  - Specialist vs generalist
```

**Cluster Bonuses (+0 to +25 pts):**
```
+10 points  - Part of cluster with 3+ wallets
+15 points  - Cluster has >65% combined win rate
```

**Final Formula:**
```python
final_score = (base_score × multiplier) + cluster_bonus
```

**Scores can exceed 100!** A score of 120+ indicates multiple red flags.

### 4. Sybil Detection
Identifies wallets controlled by the same entity:
- **Funding Analysis**: Common USDC sources
- **Behavioral Similarity**: Same markets, similar timing
- **Pattern Matching**: Correlated position sizes

### 5. Real-time Alerts
Monitors tracked wallets for new positions:
- Polls Polygon every 30 seconds (configurable)
- Sends rich notifications via Discord/Slack
- Shows wallet stats, market info, signal flags

---

## 📈 Score Interpretation

| Score | Category | Meaning | Action |
|-------|----------|---------|--------|
| **100+** | 🐋 WHALE | Confirmed insider, multiple signals | Copy trade immediately |
| **70-100** | 🔥 INSIDER | Probable insider | High priority alerts |
| **50-70** | ⭐ EDGE | Likely has edge | Add to watch list |
| **30-50** | 💪 SKILLED | Skilled trader | Monitor casually |
| **0-30** | 📊 NORMAL | Normal trader | Ignore |

---

## 🛠️ Project Structure

```
polymarket-tracker/
├── src/
│   ├── database.py      # SQLite operations (7 tables)
│   ├── indexer.py       # Blockchain data fetcher
│   ├── analyzer.py      # Wallet metrics calculator
│   ├── scorer.py        # Insider scoring algorithm
│   ├── markets.py       # Market categorization
│   ├── clustering.py    # Sybil detection
│   ├── watcher.py       # Real-time monitor
│   └── alerts.py        # Discord/Slack/Telegram
├── main.py              # Full CLI interface
├── run.py               # Simple runner
├── install.sh           # Auto-installer
├── requirements.txt     # Dependencies
└── data/                # SQLite database
```

---

## 💻 Usage Examples

### CLI Commands

```bash
# Initialize & backfill historical data
python3 main.py init --days 30

# View top insider wallets
python3 main.py leaderboard --limit 20 --min-score 50

# Track a high-scoring wallet
python3 main.py track 0x1234...abcd --details

# Start real-time monitoring
python3 main.py watch

# Check system status
python3 main.py status
```

### Simple Runner

```bash
# Continuous monitoring (default)
python3 run.py

# Single scan (good for cron jobs)
python3 run.py --mode scan --days 7

# View statistics
python3 run.py --mode stats
```

### Python API

```python
from src.scorer import InsiderScorer
from src.clustering import WalletClusterer
import asyncio

async def analyze():
    # Score a wallet
    scorer = InsiderScorer()
    scores = await scorer.calculate_insider_score("0x123...")
    print(f"Score: {scores['total_score']}")
    print(f"Multiplier: {scores['signal_multiplier']}x")

    # Find clusters
    clusterer = WalletClusterer()
    clusters = await clusterer.cluster_all_wallets()
    for cluster in clusters:
        print(f"Cluster: {cluster['wallet_count']} wallets")

asyncio.run(analyze())
```

---

## 📚 Documentation

- **[Quick Start Guide](QUICKSTART.md)** - Get running in 3 commands
- **[PRD v2 Implementation](PRD_V2_IMPLEMENTATION.md)** - Full feature documentation
- **[Upgrade Status](UPGRADE_STATUS.md)** - Migration guide from v1

---

## 🔗 Polymarket Contracts

- **CTF Exchange**: [`0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E`](https://polygonscan.com/address/0x4bfb41d5b3570defd03c39a9a4d8de6bd8b8982e)
- **Conditional Tokens**: `0x4D97DCd97eC945f40cF65F87097ACe5EA0476045`
- **USDC (Polygon)**: `0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174`

---

## ⚠️ Disclaimer

This tool is for **educational and research purposes only**.

- Prediction markets carry financial risk
- Past performance does not guarantee future results
- No guarantee of insider detection accuracy
- Use at your own risk
- Not financial advice

---

## 📜 License

MIT License - see [LICENSE](LICENSE) file for details.

---

## 🙏 Credits

Built with:
- [web3.py](https://github.com/ethereum/web3.py) - Blockchain interaction
- [Rich](https://github.com/Textualize/rich) - Terminal UI
- [Typer](https://github.com/tiangolo/typer) - CLI framework
- [aiosqlite](https://github.com/omnilib/aiosqlite) - Async SQLite

---

## 🤝 Contributing

Contributions welcome! This is an open-source research project.

**Ideas for contributions:**
- ML-based scoring improvements
- Web dashboard
- Additional alert channels
- Cross-chain cluster detection
- Auto-copy trading integration

---

**Built by traders, for traders.** 📈

Star ⭐ this repo if you find it useful!
