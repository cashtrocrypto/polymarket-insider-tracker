# Quick Start Guide

## The Easiest Way (3 Commands)

### 1. Install Everything

```bash
chmod +x install.sh && ./install.sh && source venv/bin/activate
```

### 2. Edit Your Config

Open `.env` and add your Polygon RPC URL (already there if you followed setup).

You can get a free one from [Alchemy](https://www.alchemy.com/) in 2 minutes.

### 3. Run It

```bash
python3 run.py
```

That's it! 🎉

---

## What Happens When You Run It

**First time:**
- Automatically indexes last 7 days of Polymarket trades (~5-10 min)
- Analyzes all wallets and calculates scores
- Auto-tracks the top 5 highest-scoring wallets
- Starts monitoring for new trades

**After that:**
- Polls Polygon every 30 seconds for new blocks
- Alerts when tracked wallets make moves (printed to terminal)
- Keeps running until you press `Ctrl+C`

---

## Sample Output

```
👀 Starting Continuous Monitoring

Monitoring 5 wallet(s)
  • 0x1a2b3c4d5e6f... (Score: 85.2)
  • 0x9f8e7d6c5b4a... (Score: 72.1)
  • 0x3g4h5i6j7k8l... (Score: 68.9)
  • 0x2m3n4o5p6q7r... (Score: 65.4)
  • 0x8s9t0u1v2w3x... (Score: 61.7)

⏱️  Polling every 30s
🔔 Alerts: Console

Press Ctrl+C to stop

🔥 INSIDER ALERT!
Wallet: 0x1a2b3c4d...
Score: 85.2/100
Trade: BUY $3,750.00
Market: Will Bitcoin hit $100k in 2026?
```

---

## Add Alerts (Optional)

Want alerts in Discord or Slack? Add webhook to `.env`:

```bash
# Discord
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR/WEBHOOK

# OR Slack
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

Restart and alerts will also go to your channel!

---

## Other Modes

```bash
# One-time scan (no continuous monitoring)
python3 run.py --mode scan --days 7

# View statistics
python3 run.py --mode stats

# See all options
python3 run.py --help
```

---

## Advanced Features

For more control, use the full CLI:

```bash
# View leaderboard
python3 main.py leaderboard

# Track specific wallet
python3 main.py track 0xADDRESS --details

# Start watcher (like run.py but more options)
python3 main.py watch --interval 30

# Check status
python3 main.py status
```

---

## Troubleshooting

**Can't install?**
- Make sure Python 3.11+ is installed: `python3 --version`
- If on Mac, try: `brew install python@3.11`

**"ModuleNotFoundError"?**
- Make sure virtual environment is activated: `source venv/bin/activate`
- Should see `(venv)` in your terminal prompt

**"Connection failed"?**
- Check `.env` has valid `POLYGON_RPC_URL`
- Get free one from [Alchemy](https://www.alchemy.com/)

**Takes forever?**
- First scan indexes 7 days of blockchain data
- This is normal - grab a coffee ☕
- Subsequent runs are fast

---

That's it! You're now tracking Polymarket insiders. 🔥
