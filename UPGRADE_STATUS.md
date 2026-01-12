# PRD v2 Upgrade Status

## Completed ✅

### 1. Enhanced Database Schema
- ✅ Added `profit_factor` to wallets table
- ✅ Added contrarian metrics (`contrarian_wins`, `contrarian_total`)
- ✅ Added high-impact metrics (`high_impact_wins`, `high_impact_total`)
- ✅ Added clustering fields (`cluster_id`, `funding_sources`)
- ✅ Added `last_analyzed` timestamp
- ✅ Enhanced trades table with `market_daily_volume`, `was_contrarian`, `impact_ratio`
- ✅ Enhanced markets table with `category`, `total_volume`, `final_yes_price`, `final_no_price`
- ✅ Created `clusters` table for sybil detection
- ✅ Created `funding_flows` table for tracing wallet origins
- ✅ Created `wallet_categories` table for per-category performance

### 2. New Modules
- ✅ **src/markets.py** - Market categorization (politics, sports, crypto, entertainment, science, other)
- ✅ **src/clustering.py** - Wallet clustering and sybil detection
  - Funding source analysis
  - Betting pattern similarity
  - Cluster statistics
  - Cluster bonuses

### 3. Migration Support
- ✅ Database v2 includes `migrate_from_v1()` function
- ✅ Backwards compatible with existing databases

## In Progress 🚧

### 4. Update Existing Modules

Need to update these files to use the new schema and features:

#### src/indexer.py
- [ ] Calculate `market_daily_volume` for each trade
- [ ] Detect contrarian bets (`was_contrarian`)
- [ ] Calculate `impact_ratio` (trade size / daily volume)
- [ ] Use markets.py to categorize markets

#### src/analyzer.py
- [ ] Calculate `profit_factor` metric
- [ ] Track contrarian wins/totals
- [ ] Track high-impact wins/totals
- [ ] Populate `wallet_categories` table with per-category stats
- [ ] Update `last_analyzed` timestamp

#### src/scorer.py
- [ ] Implement signal multipliers:
  - [ ] Contrarian score (0.8x - 1.5x)
  - [ ] Liquidity impact score (1.0x - 1.4x)
  - [ ] Market concentration factor (0.9x - 1.2x)
- [ ] Add cluster bonuses (+10 for 3+ wallets, +15 for >65% win rate)
- [ ] Allow scores above 100 with multipliers

#### src/alerts.py
- [ ] Include cluster information in alerts
- [ ] Add signal flags (contrarian, high-impact, specialist)
- [ ] Show "Part of 5-wallet cluster with 68% win rate" messages

#### main.py / run.py
- [ ] Add `clusters` command to show all clusters
- [ ] Add `inspect <address>` command for deep wallet analysis
- [ ] Update `track` to also track cluster members
- [ ] Update `leaderboard` to show cluster info

## New Features to Implement

### 5. Advanced Scoring
The new scoring formula from PRD Section 6:

```python
base_score = (
    win_rate_score +      # 0-40 pts
    profit_factor_score + # 0-30 pts
    consistency_score +   # 0-15 pts
    timing_score          # 0-15 pts
)

multiplier = (
    contrarian_multiplier *    # 0.8x - 1.5x
    liquidity_multiplier *     # 1.0x - 1.4x
    concentration_multiplier   # 0.9x - 1.2x
)

final_score = base_score * multiplier + cluster_bonus
```

### 6. Market Categorization
- [ ] Auto-categorize all markets on import
- [ ] Track wallet performance by category
- [ ] Detect specialists vs generalists

### 7. Funding Flow Analysis
- [ ] Index USDC transfers to wallets
- [ ] Trace back to CEX/bridge sources
- [ ] Link wallets with common funding sources

## Testing Required

- [ ] Test database migration from v1 to v2
- [ ] Test clustering algorithm on real wallets
- [ ] Test contrarian detection
- [ ] Test category classification accuracy
- [ ] Test advanced scoring with multipliers

## Quick Start with v2

To use the new features:

```bash
# Install/update
pip install -r requirements.txt

# Initialize with new schema
python3 -c "import asyncio; from src.database import Database; asyncio.run(Database().initialize())"

# Or migrate existing database
python3 -c "import asyncio; from src.database import Database; db = Database(); asyncio.run(db.initialize()); asyncio.run(db.migrate_from_v1())"

# Run normally
python3 run.py
```

## Notes

- Old database.py backed up to `src/database_v1_backup.py`
- New schema is backwards compatible
- Existing code will continue to work, just won't use new features yet
- Can migrate incrementally - update one module at a time

## Priority Next Steps

1. ✅ Update indexer.py with contrarian detection
2. ✅ Update analyzer.py with category tracking
3. ✅ Update scorer.py with multipliers
4. ⏭️ Test on real Polymarket data
5. ⏭️ Add CLI commands for new features
