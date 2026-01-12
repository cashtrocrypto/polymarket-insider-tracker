# Polymarket Insider Tracker 🔥

> Track high-performing wallets on Polymarket and get real-time alerts when they trade.

Monitors Polymarket for suspicious trading patterns - wallets with unusually high win rates, profit factors, and suspicious timing that may indicate insider knowledge.

## Features

- 🎯 **Insider Scoring** - Ranks wallets 0-100 based on win rate, profit, consistency, and timing
- 🔔 **Real-time Alerts** - Get notified via Discord/Slack when tracked wallets make moves
- 📊 **Live Dashboard** - Monitor multiple wallets simultaneously
- 💾 **SQLite Database** - Persistent tracking of trades and wallet performance
- ⚡ **Async Architecture** - Fast concurrent processing

## Quick Start

### 1. Installation

```bash
chmod +x install.sh
./install.sh
source venv/bin/activate
```

### 2. Configuration

Edit `.env` with your settings:

```bash
# Required: Polygon RPC endpoint
POLYGON_RPC_URL=https://polygon-mainnet.g.alchemy.com/v2/YOUR_KEY

# Optional: Choose one or more alert channels
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR/WEBHOOK
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

**Get a free Polygon RPC key:**
- [Alchemy](https://www.alchemy.com/) - Sign up, create app, copy URL

**Setup Discord webhook:**
- Server Settings → Integrations → Webhooks → New Webhook → Copy URL

**Setup Slack webhook:**
- [api.slack.com/apps](https://api.slack.com/apps) → Create App → Incoming Webhooks → Add to Workspace

### 3. Run

```bash
# Start monitoring
python3 run.py

# Single scan (good for cron jobs)
python3 run.py --mode scan --days 7

# View statistics
python3 run.py --mode stats
```

## How It Works

The tracker:

1. **Indexes** Polymarket trades from Polygon blockchain
2. **Analyzes** each wallet's performance (wins, losses, profit)
3. **Scores** wallets based on 4 factors:
   - **Win Rate** (0-40pts): Performance vs 50% baseline
   - **Profit Factor** (0-30pts): Total wins / total losses
   - **Consistency** (0-15pts): Similar bet sizing = suspicious
   - **Timing** (0-15pts): Trading close to resolution = very suspicious
4. **Tracks** high-scoring wallets (60+)
5. **Alerts** when they make new trades

## Insider Score Interpretation

| Score | Category | Meaning |
|-------|----------|---------|
| 70+ | 🔥 **INSIDER** | Probable insider, copy this wallet |
| 50-70 | ⭐ **EDGE** | Likely edge, strong performer |
| 30-50 | 💪 **SKILLED** | Skilled trader |
| 0-30 | 📊 **NORMAL** | Normal trader |

## Sample Alert

```
🔥 INSIDER ALERT!
Wallet: 0x1234abcd...
Score: 85.2/100
Trade: BUY $2,500.00
Market: Will Bitcoin hit $100k in 2026?
Win Rate: 78% | Profit: $45,230
```

## Commands

```bash
# Continuous monitoring (default)
python3 run.py

# Single scan mode
python3 run.py --mode scan --days 7

# Show statistics
python3 run.py --mode stats

# Advanced CLI (all features)
python3 main.py --help
```

## Advanced Usage

The tool includes a full CLI with more commands:

```bash
# View leaderboard
python3 main.py leaderboard --limit 20

# Track specific wallet
python3 main.py track 0xADDRESS --details

# Check system status
python3 main.py status

# Test alerts
python3 main.py test-alerts
```

## Project Structure

```
polymarket-tracker/
├── run.py              # Simple runner (recommended)
├── main.py             # Full CLI interface
├── install.sh          # Auto-installer
├── src/
│   ├── indexer.py      # Blockchain data fetcher
│   ├── analyzer.py     # Wallet metrics calculator
│   ├── scorer.py       # Insider scoring algorithm
│   ├── watcher.py      # Real-time monitor
│   ├── alerts.py       # Discord/Slack/Telegram
│   └── database.py     # SQLite operations
└── data/
    └── tracker.db      # Local database
```

## Requirements

- Python 3.11+
- Polygon RPC endpoint (free from Alchemy/Infura)
- Discord/Slack webhook (optional, for alerts)

## FAQ

**Q: How long does initial setup take?**
A: First run indexes 7 days of data (~5-10 minutes)

**Q: Will this work without alerts configured?**
A: Yes! Alerts print to console by default. Webhooks are optional.

**Q: How do I find high-scoring wallets to track?**
A: Run `python3 main.py leaderboard` after initial scan

**Q: Can I run this on a schedule?**
A: Yes! Use `python3 run.py --mode scan` in cron

**Q: Does this cost money?**
A: No - free RPC tier is sufficient for personal use

## Troubleshooting

**"No wallets qualified for scoring"**
- Markets need to resolve before wins/losses are calculated
- Index more historical data: `python3 run.py --mode scan --days 30`

**"Rate limit exceeded"**
- Using free RPC tier - normal, just slower
- Upgrade to paid tier for faster indexing

**"Connection failed"**
- Check your `POLYGON_RPC_URL` in `.env`
- Verify the endpoint is active

## Credits

Built with:
- [web3.py](https://github.com/ethereum/web3.py) - Ethereum/Polygon interaction
- [Rich](https://github.com/Textualize/rich) - Terminal UI
- [Typer](https://github.com/tiangolo/typer) - CLI framework

## License

MIT

---

**Disclaimer:** This tool is for educational and research purposes. Trading carries risk. Past performance does not guarantee future results.
