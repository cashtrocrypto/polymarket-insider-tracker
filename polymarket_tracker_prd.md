# PRD: Polymarket Insider Wallet Tracker

**Project Codename:** Whale Watcher  
**Created:** January 10, 2026  
**Status:** Planning  
**Owner:** Cashtro

---

## 1. Problem Statement

Polymarket is a prediction market where users bet on real-world outcomes (elections, sports, crypto events, etc.). All transactions happen on-chain (Polygon network), which means every bet is publicly visible.

Some wallets consistently win with unusual accuracy - potentially indicating access to insider information or superior analysis. By identifying and tracking these "smart money" wallets, we can:

1. Discover high-conviction bets before markets move
2. Copy trade positions with proven track records
3. Get early signals on market sentiment shifts

---

## 2. What is Polymarket? (Background)

Polymarket is a decentralized prediction market built on Polygon (an Ethereum Layer 2). Here's how it works:

- **Markets:** Binary outcome markets (Yes/No) on real-world events
- **Shares:** You buy shares priced $0.01 - $0.99 representing probability
- **Resolution:** When event concludes, winning shares pay $1.00, losing shares pay $0
- **On-chain:** All trades are smart contract interactions on Polygon

**Key Polymarket Contracts:**
- CTF Exchange: `0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E`
- Conditional Tokens: `0x4D97DCd97eC945f40cF65F87097ACe5EA0476045`
- USDC (Polygon): `0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174`

---

## 3. Core Features (MVP)

### 3.1 Wallet Discovery Engine
**Goal:** Automatically identify wallets with suspicious win rates

**Inputs:**
- Historical Polymarket trades (via Polygon RPC or TheGraph)
- Market resolution data

**Algorithm:**
- Track all wallets that have traded on Polymarket
- Calculate metrics per wallet:
  - Total trades
  - Win rate (% of resolved markets won)
  - Profit factor (total wins / total losses)
  - Average position size
  - Timing score (how close to resolution did they bet?)

**Output:**
- Ranked list of "insider" wallets with confidence scores

### 3.2 Real-time Position Tracker
**Goal:** Monitor tracked wallets for new positions

**Functionality:**
- Watch list of flagged wallets
- Detect when they enter new positions
- Capture: market, direction (Yes/No), size, entry price

### 3.3 Alert System
**Goal:** Notify user when tracked wallet makes a move

**Channels (pick one for MVP):**
- Terminal/CLI output
- Discord webhook
- Telegram bot

**Alert includes:**
- Wallet address (shortened)
- Wallet stats (win rate, profit factor)
- Market name and URL
- Position direction and size
- Current market odds

---

## 4. Technical Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    POLYMARKET TRACKER                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐      │
│  │   Polygon    │───▶│   Indexer    │───▶│   Database   │      │
│  │     RPC      │    │   Service    │    │   (SQLite)   │      │
│  └──────────────┘    └──────────────┘    └──────────────┘      │
│                                                    │            │
│                                                    ▼            │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐      │
│  │   Watcher    │◀───│   Scorer     │◀───│   Analyzer   │      │
│  │   Service    │    │   Engine     │    │   Module     │      │
│  └──────────────┘    └──────────────┘    └──────────────┘      │
│         │                                                       │
│         ▼                                                       │
│  ┌──────────────┐                                              │
│  │    Alerts    │                                              │
│  │   (Discord)  │                                              │
│  └──────────────┘                                              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 4.1 Tech Stack

| Component | Technology | Why |
|-----------|------------|-----|
| Language | Python 3.11+ | Fast iteration, great web3 libs |
| Blockchain | web3.py / Polygon RPC | Direct chain access |
| Database | SQLite | Simple, no setup, portable |
| Scheduler | APScheduler | Background polling |
| Alerts | Discord webhooks | Free, easy, mobile notifications |
| CLI | Typer/Click | Nice developer experience |

### 4.2 Data Sources

**Option A: Direct RPC (Recommended for MVP)**
- Alchemy or Infura Polygon endpoint
- Query historical logs from Polymarket contracts
- Free tier sufficient for MVP

**Option B: TheGraph (If available)**
- Polymarket subgraph for indexed data
- Faster queries but may have indexing delays

**Option C: Dune Analytics**
- Pre-built queries available
- Good for research, less good for real-time

---

## 5. Database Schema

```sql
-- Wallets we're tracking
CREATE TABLE wallets (
    address TEXT PRIMARY KEY,
    first_seen TIMESTAMP,
    total_trades INTEGER DEFAULT 0,
    wins INTEGER DEFAULT 0,
    losses INTEGER DEFAULT 0,
    total_volume_usd REAL DEFAULT 0,
    profit_usd REAL DEFAULT 0,
    win_rate REAL DEFAULT 0,
    profit_factor REAL DEFAULT 0,
    -- Core scoring
    insider_score REAL DEFAULT 0,
    -- Advanced metrics
    contrarian_wins INTEGER DEFAULT 0,
    contrarian_total INTEGER DEFAULT 0,
    high_impact_wins INTEGER DEFAULT 0,
    high_impact_total INTEGER DEFAULT 0,
    -- Clustering
    cluster_id TEXT,
    funding_sources TEXT,  -- JSON array of source addresses
    -- Tracking
    is_tracked BOOLEAN DEFAULT FALSE,
    last_analyzed TIMESTAMP
);

-- All trades we've indexed
CREATE TABLE trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tx_hash TEXT UNIQUE,
    wallet_address TEXT,
    market_id TEXT,
    direction TEXT, -- 'YES' or 'NO'
    shares REAL,
    price REAL,
    cost_usd REAL,
    timestamp TIMESTAMP,
    -- For advanced scoring
    market_daily_volume REAL,  -- Volume on that market that day
    was_contrarian BOOLEAN,    -- Did they bet against consensus?
    impact_ratio REAL,         -- Their trade size / daily volume
    FOREIGN KEY (wallet_address) REFERENCES wallets(address)
);

-- Market metadata
CREATE TABLE markets (
    market_id TEXT PRIMARY KEY,
    question TEXT,
    category TEXT,  -- 'politics', 'sports', 'crypto', 'entertainment', 'science', 'other'
    outcome TEXT,   -- NULL if unresolved, 'YES' or 'NO' when resolved
    resolved_at TIMESTAMP,
    polymarket_url TEXT,
    total_volume REAL,
    -- For contrarian detection
    final_yes_price REAL,  -- Price right before resolution
    final_no_price REAL
);

-- Active positions for tracked wallets
CREATE TABLE positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    wallet_address TEXT,
    market_id TEXT,
    direction TEXT,
    shares REAL,
    avg_entry_price REAL,
    current_value_usd REAL,
    unrealized_pnl REAL,
    FOREIGN KEY (wallet_address) REFERENCES wallets(address),
    FOREIGN KEY (market_id) REFERENCES markets(market_id)
);

-- Wallet clusters (sybil detection)
CREATE TABLE clusters (
    cluster_id TEXT PRIMARY KEY,
    wallet_count INTEGER DEFAULT 0,
    combined_trades INTEGER DEFAULT 0,
    combined_wins INTEGER DEFAULT 0,
    combined_win_rate REAL DEFAULT 0,
    combined_volume_usd REAL DEFAULT 0,
    common_funding_source TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- Funding flow tracking
CREATE TABLE funding_flows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_address TEXT,
    to_address TEXT,
    amount_usd REAL,
    tx_hash TEXT,
    timestamp TIMESTAMP,
    source_type TEXT  -- 'cex', 'bridge', 'eoa', 'contract'
);

-- Category performance per wallet
CREATE TABLE wallet_categories (
    wallet_address TEXT,
    category TEXT,
    trades INTEGER DEFAULT 0,
    wins INTEGER DEFAULT 0,
    volume_usd REAL DEFAULT 0,
    profit_usd REAL DEFAULT 0,
    PRIMARY KEY (wallet_address, category),
    FOREIGN KEY (wallet_address) REFERENCES wallets(address)
);
```

---

## 6. Insider Scoring Algorithm

The "insider score" determines how likely a wallet is to have edge. Calculated as:

### 6.1 Core Parameters (100 points)

```python
def calculate_insider_score(wallet):
    # Minimum activity threshold
    if wallet.total_trades < 10:
        return 0
    
    # Base score from win rate (0-40 points)
    # 50% = 0 points, 70%+ = 40 points
    win_rate_score = max(0, (wallet.win_rate - 0.5) * 200)
    
    # Profit factor bonus (0-30 points)
    # profit_factor = total_profit / total_loss
    profit_score = min(30, wallet.profit_factor * 10)
    
    # Size consistency (0-15 points)
    # Insiders often bet similar amounts
    consistency_score = calculate_bet_consistency(wallet)
    
    # Timing score (0-15 points)
    # Betting right before resolution is suspicious
    timing_score = calculate_timing_score(wallet)
    
    base_score = win_rate_score + profit_score + consistency_score + timing_score
    
    # Apply multipliers from advanced signals
    multiplier = calculate_signal_multiplier(wallet)
    
    return base_score * multiplier
```

### 6.2 Advanced Signal Multipliers

These amplify or dampen the base score based on behavioral patterns:

```python
def calculate_signal_multiplier(wallet):
    multiplier = 1.0
    
    # Contrarian score (0.8x - 1.5x)
    # Betting against crowd consensus and winning = strong signal
    contrarian = calculate_contrarian_score(wallet)
    multiplier *= contrarian
    
    # Liquidity impact score (1.0x - 1.4x)
    # Large bets on thin markets that still win = suspicious
    liquidity = calculate_liquidity_score(wallet)
    multiplier *= liquidity
    
    # Market concentration factor (0.9x - 1.2x)
    # Specialists in one domain might have real expertise
    # Generalists who win everywhere = more likely insider
    concentration = calculate_concentration_factor(wallet)
    multiplier *= concentration
    
    return multiplier
```

#### Contrarian Score (0.8x - 1.5x multiplier)
```python
def calculate_contrarian_score(wallet):
    """
    Measures how often wallet bets against market consensus and wins.
    - Consensus = market price > 65% in one direction
    - Contrarian bet = betting on the <35% side
    - Winning contrarian bets = very strong insider signal
    """
    contrarian_wins = 0
    contrarian_total = 0
    
    for trade in wallet.trades:
        market_price = trade.price  # What they paid
        if market_price < 0.35:  # They bet on the underdog
            contrarian_total += 1
            if trade.won:
                contrarian_wins += 1
    
    if contrarian_total < 3:
        return 1.0  # Not enough data
    
    contrarian_win_rate = contrarian_wins / contrarian_total
    
    # 50% contrarian win rate = 1.0x (still impressive)
    # 70%+ contrarian win rate = 1.5x (very suspicious)
    # <30% = 0.8x (penalty for bad contrarian bets)
    return 0.8 + (contrarian_win_rate * 0.7)
```

#### Liquidity Impact Score (1.0x - 1.4x multiplier)
```python
def calculate_liquidity_score(wallet):
    """
    Measures if wallet makes large bets relative to market liquidity.
    Big bets on thin markets that win = likely has information.
    """
    high_impact_wins = 0
    high_impact_total = 0
    
    for trade in wallet.trades:
        # Trade size as % of market's daily volume
        impact_ratio = trade.size_usd / trade.market_daily_volume
        
        if impact_ratio > 0.05:  # Trade was >5% of daily volume
            high_impact_total += 1
            if trade.won:
                high_impact_wins += 1
    
    if high_impact_total < 2:
        return 1.0  # Not enough data
    
    # Winning big on illiquid markets = 1.4x max
    impact_win_rate = high_impact_wins / high_impact_total
    return 1.0 + (impact_win_rate * 0.4)
```

#### Market Concentration Factor (0.9x - 1.2x multiplier)
```python
def calculate_concentration_factor(wallet):
    """
    Measures how spread out the wallet's bets are across categories.
    - Specialist (80%+ in one category) = could be domain expert (0.9x)
    - Generalist who wins across categories = more likely insider (1.2x)
    """
    category_distribution = get_category_distribution(wallet)
    max_category_share = max(category_distribution.values())
    num_categories = len([c for c in category_distribution.values() if c > 0.05])
    
    if max_category_share > 0.8:
        # Specialist - slight penalty (could just be expert)
        return 0.9
    elif num_categories >= 4 and wallet.win_rate > 0.6:
        # Generalist with high win rate across categories
        return 1.2
    else:
        return 1.0
```

### 6.3 Wallet Clustering (Sybil Detection)

Identifies wallets that are likely controlled by the same entity:

```python
def cluster_wallets(all_wallets):
    """
    Groups wallets that share:
    1. Common funding source
    2. Similar betting patterns
    3. Coordinated timing
    """
    clusters = []
    
    for wallet in all_wallets:
        # Check funding source (where did their USDC come from?)
        funding_source = get_funding_source(wallet.address)
        
        # Check for behavioral similarity
        for cluster in clusters:
            if shares_funding_source(wallet, cluster):
                cluster.add(wallet)
                break
            if betting_pattern_similarity(wallet, cluster) > 0.85:
                cluster.add(wallet)
                break
        else:
            # No matching cluster, create new one
            clusters.append(Cluster([wallet]))
    
    return clusters

def get_funding_source(address):
    """
    Traces back USDC deposits to find original source.
    Looks for: CEX withdrawals, bridge transactions, other wallets.
    """
    deposits = get_usdc_transfers_to(address)
    sources = set()
    
    for deposit in deposits:
        # Recursively trace if from another EOA
        if is_eoa(deposit.from_address):
            sources.add(trace_to_origin(deposit.from_address))
        else:
            sources.add(deposit.from_address)  # Contract (CEX, bridge)
    
    return sources
```

**Why Clustering Matters:**
- One person running 10 wallets looks like 10 independent "insiders"
- Clustering reveals the true entities
- Combined stats across a cluster = better signal

### 6.4 Scoring Thresholds

| Score | Classification | Action |
|-------|---------------|--------|
| 0-30 | Normal trader | Ignore |
| 30-50 | Skilled trader | Monitor casually |
| 50-70 | Likely has edge | Add to watch list |
| 70-100 | Probable insider | High priority alerts |
| 100+ | Confirmed whale | Copy trade immediately |

**Cluster bonuses:**
- If wallet is part of a cluster with 3+ wallets, add +10 to score
- If cluster has combined win rate >65%, add +15 to score

---

## 7. File Structure

```
polymarket-tracker/
├── README.md
├── requirements.txt
├── .env.example
├── config.py
├── main.py                 # CLI entry point
├── src/
│   ├── __init__.py
│   ├── indexer.py         # Fetch trades from chain
│   ├── markets.py         # Market metadata & categories
│   ├── analyzer.py        # Calculate wallet metrics
│   ├── scorer.py          # Insider scoring algorithm
│   ├── clustering.py      # Sybil detection & wallet grouping
│   ├── watcher.py         # Real-time monitoring
│   ├── alerts.py          # Discord/Telegram notifications
│   └── database.py        # SQLite operations
├── contracts/
│   └── abis/              # Polymarket contract ABIs
├── data/
│   └── tracker.db         # SQLite database
└── tests/
    └── ...
```

---

## 8. MVP User Flow

### Initial Setup (One-time)
```bash
# Clone and install
git clone <repo>
cd polymarket-tracker
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with your Polygon RPC URL and Discord webhook

# Initialize database and backfill historical data
python main.py init --days 30
```

### Daily Usage
```bash
# See top insider wallets
python main.py leaderboard

# Track a specific wallet
python main.py track 0x123...abc

# Start watching for new trades
python main.py watch

# Get alerts on specific market
python main.py watch --market "Will Trump win 2024?"
```

---

## 9. Claude Code Prompts

Use these prompts sequentially to build the project:

### Prompt 1: Project Setup
```
Create a new Python project called "polymarket-tracker" with:
- pyproject.toml with dependencies: web3, python-dotenv, typer, requests, aiosqlite
- .env.example with POLYGON_RPC_URL and DISCORD_WEBHOOK_URL placeholders
- Basic README.md
- The file structure from the PRD
- config.py that loads environment variables
```

### Prompt 2: Database Layer
```
Using the schema from the PRD (Section 5), create src/database.py with:
- Function to initialize SQLite database with all tables (wallets, trades, markets, positions, clusters, funding_flows, wallet_categories)
- CRUD operations for all tables
- Use aiosqlite for async operations
- Include proper error handling and connection management
```

### Prompt 3: Blockchain Indexer
```
Create src/indexer.py that:
- Connects to Polygon via RPC
- Fetches OrderFilled events from Polymarket CTF Exchange contract
- Parses trade data (wallet, market, direction, size, price)
- Calculates impact_ratio (trade size / market daily volume)
- Detects if trade was contrarian (betting on <35% side)
- Handles pagination for historical queries
- Stores trades in the database
Reference contract: 0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E
```

### Prompt 4: Market Metadata Fetcher
```
Create src/markets.py that:
- Fetches market metadata from Polymarket API (question, category, status)
- Updates market outcomes when resolved
- Captures final prices before resolution (for contrarian detection)
- Categorizes markets into: politics, sports, crypto, entertainment, science, other
- Calculates daily volume per market
```

### Prompt 5: Wallet Analyzer
```
Create src/analyzer.py that:
- Queries all trades for a wallet from the database
- Calculates basic metrics: total trades, wins, losses, win rate, profit factor
- Calculates advanced metrics: contrarian_wins, high_impact_wins
- Populates wallet_categories table with per-category performance
- Updates wallet record with all calculated metrics
- Can run against all wallets or a specific one
```

### Prompt 6: Insider Scorer
```
Create src/scorer.py implementing the full insider scoring algorithm from PRD Section 6:

Core scoring (100 points):
- Win rate score (0-40 points)
- Profit factor score (0-30 points)  
- Bet consistency score (0-15 points)
- Timing score (0-15 points)

Signal multipliers:
- Contrarian score (0.8x - 1.5x)
- Liquidity impact score (1.0x - 1.4x)
- Market concentration factor (0.9x - 1.2x)

Include cluster bonuses when wallet is part of identified cluster.
Function to score all wallets and rank them.
```

### Prompt 7: Wallet Clustering (Sybil Detection)
```
Create src/clustering.py that:
- Traces USDC funding sources for each wallet
- Identifies common funding sources across wallets
- Calculates betting pattern similarity between wallets
- Groups wallets into clusters based on:
  - Shared funding source
  - Similar bet timing patterns
  - High behavioral correlation (>85% similarity)
- Stores clusters in database
- Calculates combined cluster statistics
```

### Prompt 8: Real-time Watcher
```
Create src/watcher.py that:
- Subscribes to new blocks on Polygon
- Filters for Polymarket trades from tracked wallets
- Calls alert system when tracked wallet makes a trade
- Also watches for trades from any wallet in same cluster
- Runs as a background service
```

### Prompt 9: Alert System
```
Create src/alerts.py that:
- Sends Discord webhook notifications
- Formats alerts nicely with:
  - Wallet stats (win rate, profit factor, insider score)
  - Cluster info if applicable (e.g., "Part of 5-wallet cluster with 68% win rate")
  - Signal flags (contrarian bet, high-impact, etc.)
  - Market info and Polymarket link
  - Trade details (direction, size, entry price)
- Has rate limiting to avoid spam
- Priority levels based on insider score
```

### Prompt 10: CLI Interface
```
Create main.py using Typer with commands:
- init: Initialize database and optionally backfill history
- leaderboard: Show top insider wallets by score
- clusters: Show identified wallet clusters
- track <address>: Add wallet to watch list (also tracks cluster members)
- untrack <address>: Remove wallet from watch list
- watch: Start real-time monitoring
- analyze: Recalculate all wallet metrics and clusters
- inspect <address>: Deep dive on single wallet stats
```

---

## 10. Success Metrics

**MVP is "done" when:**
- [ ] Can backfill 30 days of Polymarket trades
- [ ] Identifies at least 10 wallets with 60%+ win rate
- [ ] Detects at least 2 wallet clusters (potential sybils)
- [ ] Flags contrarian winners correctly
- [ ] Real-time alerts work within 30 seconds of on-chain trade
- [ ] Discord notifications include all signal flags

**Future versions:**
- Web dashboard
- Auto-copy trading integration
- Multiple prediction market support (Kalshi, etc.)
- ML-based scoring improvements
- Cross-chain cluster detection (if insiders use different chains)

---

## 11. Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| RPC rate limits | Can't index fast enough | Use paid tier or multiple providers |
| Contract changes | Indexer breaks | Monitor for new contract deployments |
| False positives | Track bad wallets | Require minimum trade count, manual review |
| Wallet rotation | Insiders use fresh wallets | Track funding sources, cluster analysis |

---

## 12. Resources

- [Polymarket Docs](https://docs.polymarket.com)
- [Polygon RPC Providers](https://docs.polygon.technology/tools/network/)
- [web3.py Documentation](https://web3py.readthedocs.io)
- [Conditional Tokens Framework](https://docs.gnosis.io/conditionaltokens/)
