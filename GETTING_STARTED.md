# Getting Started with Polymarket Insider Tracker

## Installation

1. **Install Python dependencies:**
```bash
pip install -r requirements.txt
```

2. **Configure your environment:**
```bash
# Your RPC URL is already set in .env
# Optionally add Discord webhook for alerts
```

Your `.env` file already contains:
- ✅ `POLYGON_RPC_URL` - Configured with Alchemy endpoint

Optional additions to `.env`:
```bash
# For Discord alerts (highly recommended)
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR_WEBHOOK_URL

# For Telegram alerts (optional)
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

## Quick Start Workflow

### Step 1: Initialize and Index Historical Data

```bash
python3 main.py init --days 30
```

This will:
- Create the SQLite database
- Fetch 30 days of Polymarket trades from Polygon
- Analyze all wallets
- Calculate insider scores

**Expected time:** 5-10 minutes (depends on RPC speed)

### Step 2: View the Leaderboard

```bash
python3 main.py leaderboard --limit 20
```

This shows the top 20 wallets ranked by insider score.

### Step 3: Track High-Scoring Wallets

Pick wallets with scores 50+ and track them:

```bash
python3 main.py track 0x1234...abcd --details
```

The `--details` flag shows the full scoring breakdown.

### Step 4: Start Real-Time Monitoring

```bash
python3 main.py watch
```

This will:
- Monitor Polygon for new blocks
- Detect trades from your tracked wallets
- Send Discord alerts when they make moves

Press `Ctrl+C` to stop.

## Common Commands

### Check System Status
```bash
python3 main.py status
```

Shows database stats, tracked wallets, and alert configuration.

### Re-analyze Wallets
```bash
python3 main.py analyze
```

Recalculates all metrics and scores. Run this after indexing more data.

### Test Alerts
```bash
python3 main.py test-alerts
```

Sends a test message to Discord to verify your webhook works.

## Understanding the Scores

**Insider Score (0-100):**
- 🔥 **70+ (INSIDER)**: Probable insider, copy this wallet
- ⭐ **50-70 (EDGE)**: Likely edge, strong performer
- 💪 **30-50 (SKILLED)**: Skilled trader
- 📊 **0-30 (NORMAL)**: Normal trader

**Score Components:**
- Win Rate (40pts): Performance vs 50% baseline
- Profit Factor (30pts): Total wins / total losses
- Consistency (15pts): Bet size patterns
- Timing (15pts): How close to market resolution they bet

## Tips

1. **Start with 7-30 days of data** - Enough to identify patterns without long initial sync

2. **Track 5-10 high-scoring wallets** - Focus on scores 60+

3. **Set up Discord alerts** - Essential for real-time notifications

4. **Re-analyze daily** - Markets resolve, metrics change

5. **Monitor timing scores** - High timing scores (10+) are suspicious

## Troubleshooting

### "No wallets qualified for scoring"
- Markets need to resolve before wins/losses can be calculated
- Try indexing more historical data
- Check that markets have `outcome` data

### "Rate limit exceeded"
- Your RPC provider is throttling requests
- Reduce chunk size in indexer
- Use paid RPC tier for faster indexing

### "Discord webhook failed"
- Verify webhook URL in `.env`
- Test with: `python3 main.py test-alerts`
- Check webhook hasn't been deleted in Discord

### "No events found"
- Contract address or RPC might be incorrect
- Verify connection: check logs for "Connected to Polygon"
- Try shorter time range

## File Structure

```
polymarket-tracker/
├── main.py              # CLI interface
├── config.py            # Configuration
├── requirements.txt     # Dependencies
├── .env                 # Your RPC URL and secrets
├── src/
│   ├── database.py      # SQLite operations
│   ├── indexer.py       # Blockchain data fetching
│   ├── analyzer.py      # Wallet metrics
│   ├── scorer.py        # Insider scoring
│   ├── watcher.py       # Real-time monitoring
│   └── alerts.py        # Discord/Telegram alerts
├── contracts/abis/      # Contract ABIs
│   └── ctf_exchange.json
├── data/
│   └── tracker.db       # SQLite database (created on init)
└── tests/               # Test scripts
```

## Next Steps

1. Run `python3 main.py init --days 7` to get started quickly
2. View the leaderboard
3. Track a few high-scoring wallets
4. Set up Discord webhook for alerts
5. Start the watcher

Happy hunting! 🔥
