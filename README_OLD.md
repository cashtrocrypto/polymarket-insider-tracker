# Polymarket Insider Tracker (Whale Watcher)

Track high-performing wallets on Polymarket prediction markets to identify potential insider traders and copy their positions.

## Overview

Polymarket is a decentralized prediction market on Polygon where users bet on real-world outcomes. All trades are on-chain and publicly visible. This tool:

1. **Discovers** wallets with suspicious win rates and profit patterns
2. **Tracks** them in real-time for new positions
3. **Alerts** you via Discord when they make moves

## Features

- **Wallet Discovery Engine**: Automatically identify high-performing wallets
- **Insider Scoring**: Proprietary algorithm scoring wallets 0-100 based on win rate, profit factor, timing, and consistency
- **Real-time Monitoring**: Watch tracked wallets and get notified within 30 seconds of new positions
- **Discord Alerts**: Rich notifications with wallet stats, market info, and direct links

## Quick Start

### Prerequisites

- Python 3.11+
- Polygon RPC API key (free from [Alchemy](https://www.alchemy.com/) or [Infura](https://infura.io/))
- Discord webhook URL (optional, for alerts)

### Installation

```bash
# Clone the repository (or navigate to project directory)
cd polymarket-tracker

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your RPC URL and Discord webhook
```

### Usage

```bash
# Initialize database and backfill 30 days of history
python3 main.py init --days 30

# View top insider wallets
python3 main.py leaderboard

# Track a specific wallet
python3 main.py track 0x1234...abcd --details

# Remove wallet from tracking
python3 main.py untrack 0x1234...abcd

# Start real-time monitoring
python3 main.py watch

# Recalculate all wallet metrics
python3 main.py analyze

# Show system status
python3 main.py status

# Test Discord alerts
python3 main.py test-alerts
```

### All Available Commands

| Command | Description |
|---------|-------------|
| `init` | Initialize database and backfill historical data |
| `leaderboard` | Show top insider wallets by score |
| `track <address>` | Add a wallet to tracking list |
| `untrack <address>` | Remove wallet from tracking |
| `watch` | Start real-time monitoring |
| `analyze` | Recalculate all wallet metrics and scores |
| `status` | Show system status and statistics |
| `test-alerts` | Test alert system configuration |

## Architecture

```
┌─────────────────────────────────────────────────────┐
│               POLYMARKET TRACKER                    │
├─────────────────────────────────────────────────────┤
│                                                     │
│  Polygon RPC → Indexer → Database (SQLite)         │
│                              ↓                      │
│                          Analyzer → Scorer          │
│                              ↓                      │
│                          Watcher → Alerts           │
│                                                     │
└─────────────────────────────────────────────────────┘
```

## Insider Scoring

Wallets are scored 0-100 based on:

- **Win Rate** (40pts): Performance vs 50% baseline
- **Profit Factor** (30pts): Total wins / total losses
- **Consistency** (15pts): Bet size patterns
- **Timing** (15pts): How close to resolution they bet

**Score Interpretation:**
- 0-30: Normal trader
- 30-50: Skilled trader
- 50-70: Likely edge
- 70+: Probable insider (copy this wallet)

## Project Structure

```
polymarket-tracker/
├── main.py                 # CLI entry point
├── config.py              # Configuration
├── src/
│   ├── indexer.py         # Fetch trades from chain
│   ├── analyzer.py        # Calculate wallet metrics
│   ├── scorer.py          # Insider scoring algorithm
│   ├── watcher.py         # Real-time monitoring
│   ├── alerts.py          # Discord notifications
│   └── database.py        # SQLite operations
├── contracts/abis/        # Polymarket contract ABIs
└── data/tracker.db        # SQLite database
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black .

# Lint
ruff check .
```

## Polymarket Contracts

- **CTF Exchange**: `0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E`
- **Conditional Tokens**: `0x4D97DCd97eC945f40cF65F87097ACe5EA0476045`
- **USDC (Polygon)**: `0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174`

## Roadmap

- [x] Project setup
- [x] Database schema implementation
- [x] Blockchain indexer
- [x] Wallet analyzer
- [x] Insider scoring algorithm
- [x] Real-time watcher
- [x] Discord alerts
- [x] CLI interface

**MVP Complete!** All core features implemented.

## Resources

- [Polymarket Docs](https://docs.polymarket.com)
- [Polygon RPC Providers](https://docs.polygon.technology/tools/network/)
- [web3.py Documentation](https://web3py.readthedocs.io)

## License

MIT
