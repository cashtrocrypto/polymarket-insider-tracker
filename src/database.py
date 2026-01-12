"""Database operations for Polymarket Tracker v2 - Enhanced Schema"""
import aiosqlite
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path
import config


class Database:
    """Async SQLite database manager for Polymarket Tracker with advanced features"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or config.DB_PATH

    async def initialize(self):
        """Initialize database and create all tables"""
        async with aiosqlite.connect(self.db_path) as db:
            # Wallets table with enhanced fields
            await db.execute("""
                CREATE TABLE IF NOT EXISTS wallets (
                    address TEXT PRIMARY KEY,
                    first_seen TIMESTAMP,
                    total_trades INTEGER DEFAULT 0,
                    wins INTEGER DEFAULT 0,
                    losses INTEGER DEFAULT 0,
                    total_volume_usd REAL DEFAULT 0,
                    profit_usd REAL DEFAULT 0,
                    win_rate REAL DEFAULT 0,
                    profit_factor REAL DEFAULT 0,
                    insider_score REAL DEFAULT 0,
                    contrarian_wins INTEGER DEFAULT 0,
                    contrarian_total INTEGER DEFAULT 0,
                    high_impact_wins INTEGER DEFAULT 0,
                    high_impact_total INTEGER DEFAULT 0,
                    cluster_id TEXT,
                    funding_sources TEXT,
                    is_tracked BOOLEAN DEFAULT FALSE,
                    last_analyzed TIMESTAMP
                )
            """)

            # Trades table with advanced metrics
            await db.execute("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tx_hash TEXT UNIQUE,
                    wallet_address TEXT,
                    market_id TEXT,
                    direction TEXT,
                    shares REAL,
                    price REAL,
                    cost_usd REAL,
                    timestamp TIMESTAMP,
                    market_daily_volume REAL,
                    was_contrarian BOOLEAN DEFAULT FALSE,
                    impact_ratio REAL,
                    FOREIGN KEY (wallet_address) REFERENCES wallets(address)
                )
            """)

            # Markets table with categories
            await db.execute("""
                CREATE TABLE IF NOT EXISTS markets (
                    market_id TEXT PRIMARY KEY,
                    question TEXT,
                    category TEXT,
                    outcome TEXT,
                    resolved_at TIMESTAMP,
                    polymarket_url TEXT,
                    total_volume REAL,
                    final_yes_price REAL,
                    final_no_price REAL
                )
            """)

            # Positions table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS positions (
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
                )
            """)

            # Clusters table (sybil detection)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS clusters (
                    cluster_id TEXT PRIMARY KEY,
                    wallet_count INTEGER DEFAULT 0,
                    combined_trades INTEGER DEFAULT 0,
                    combined_wins INTEGER DEFAULT 0,
                    combined_win_rate REAL DEFAULT 0,
                    combined_volume_usd REAL DEFAULT 0,
                    common_funding_source TEXT,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP
                )
            """)

            # Funding flows table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS funding_flows (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    from_address TEXT,
                    to_address TEXT,
                    amount_usd REAL,
                    tx_hash TEXT,
                    timestamp TIMESTAMP,
                    source_type TEXT
                )
            """)

            # Wallet categories performance
            await db.execute("""
                CREATE TABLE IF NOT EXISTS wallet_categories (
                    wallet_address TEXT,
                    category TEXT,
                    trades INTEGER DEFAULT 0,
                    wins INTEGER DEFAULT 0,
                    volume_usd REAL DEFAULT 0,
                    profit_usd REAL DEFAULT 0,
                    PRIMARY KEY (wallet_address, category),
                    FOREIGN KEY (wallet_address) REFERENCES wallets(address)
                )
            """)

            # Create indexes
            await db.execute("CREATE INDEX IF NOT EXISTS idx_trades_wallet ON trades(wallet_address)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_trades_market ON trades(market_id)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_trades_timestamp ON trades(timestamp)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_trades_contrarian ON trades(was_contrarian)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_wallets_score ON wallets(insider_score DESC)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_wallets_tracked ON wallets(is_tracked)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_wallets_cluster ON wallets(cluster_id)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_markets_category ON markets(category)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_funding_to ON funding_flows(to_address)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_funding_from ON funding_flows(from_address)")

            await db.commit()

    async def migrate_from_v1(self):
        """Migrate existing v1 database to v2 schema"""
        async with aiosqlite.connect(self.db_path) as db:
            # Add new columns to wallets table
            try:
                await db.execute("ALTER TABLE wallets ADD COLUMN profit_factor REAL DEFAULT 0")
            except: pass
            try:
                await db.execute("ALTER TABLE wallets ADD COLUMN contrarian_wins INTEGER DEFAULT 0")
            except: pass
            try:
                await db.execute("ALTER TABLE wallets ADD COLUMN contrarian_total INTEGER DEFAULT 0")
            except: pass
            try:
                await db.execute("ALTER TABLE wallets ADD COLUMN high_impact_wins INTEGER DEFAULT 0")
            except: pass
            try:
                await db.execute("ALTER TABLE wallets ADD COLUMN high_impact_total INTEGER DEFAULT 0")
            except: pass
            try:
                await db.execute("ALTER TABLE wallets ADD COLUMN cluster_id TEXT")
            except: pass
            try:
                await db.execute("ALTER TABLE wallets ADD COLUMN funding_sources TEXT")
            except: pass
            try:
                await db.execute("ALTER TABLE wallets ADD COLUMN last_analyzed TIMESTAMP")
            except: pass

            # Add new columns to trades table
            try:
                await db.execute("ALTER TABLE trades ADD COLUMN market_daily_volume REAL")
            except: pass
            try:
                await db.execute("ALTER TABLE trades ADD COLUMN was_contrarian BOOLEAN DEFAULT FALSE")
            except: pass
            try:
                await db.execute("ALTER TABLE trades ADD COLUMN impact_ratio REAL")
            except: pass

            # Add new columns to markets table
            try:
                await db.execute("ALTER TABLE markets ADD COLUMN category TEXT")
            except: pass
            try:
                await db.execute("ALTER TABLE markets ADD COLUMN total_volume REAL")
            except: pass
            try:
                await db.execute("ALTER TABLE markets ADD COLUMN final_yes_price REAL")
            except: pass
            try:
                await db.execute("ALTER TABLE markets ADD COLUMN final_no_price REAL")
            except: pass

            await db.commit()

    # ==================== WALLET OPERATIONS ====================

    async def insert_wallet(self, address: str, first_seen: datetime = None) -> None:
        """Insert a new wallet or ignore if exists"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR IGNORE INTO wallets (address, first_seen)
                VALUES (?, ?)
            """, (address, first_seen or datetime.now()))
            await db.commit()

    async def get_wallet(self, address: str) -> Optional[Dict[str, Any]]:
        """Get wallet by address"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM wallets WHERE address = ?", (address,)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    wallet = dict(row)
                    # Parse JSON fields
                    if wallet.get('funding_sources'):
                        try:
                            wallet['funding_sources'] = json.loads(wallet['funding_sources'])
                        except:
                            wallet['funding_sources'] = []
                    return wallet
                return None

    async def update_wallet_metrics(
        self,
        address: str,
        **kwargs
    ) -> None:
        """Update wallet metrics with any provided fields"""
        if not kwargs:
            return

        # Handle JSON serialization for funding_sources
        if 'funding_sources' in kwargs and isinstance(kwargs['funding_sources'], list):
            kwargs['funding_sources'] = json.dumps(kwargs['funding_sources'])

        updates = []
        params = []

        for key, value in kwargs.items():
            updates.append(f"{key} = ?")
            params.append(value)

        params.append(address)
        query = f"UPDATE wallets SET {', '.join(updates)} WHERE address = ?"

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(query, params)
            await db.commit()

    async def set_wallet_tracked(self, address: str, tracked: bool = True) -> None:
        """Mark a wallet as tracked or untracked"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE wallets SET is_tracked = ? WHERE address = ?",
                (tracked, address)
            )
            await db.commit()

    async def get_tracked_wallets(self) -> List[Dict[str, Any]]:
        """Get all tracked wallets"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM wallets WHERE is_tracked = TRUE ORDER BY insider_score DESC"
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_top_wallets(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get top wallets by insider score"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM wallets ORDER BY insider_score DESC LIMIT ?",
                (limit,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_all_wallets(self) -> List[Dict[str, Any]]:
        """Get all wallets"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM wallets") as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_wallets_by_cluster(self, cluster_id: str) -> List[Dict[str, Any]]:
        """Get all wallets in a cluster"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM wallets WHERE cluster_id = ?",
                (cluster_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    # ==================== TRADE OPERATIONS ====================

    async def insert_trade(
        self,
        tx_hash: str,
        wallet_address: str,
        market_id: str,
        direction: str,
        shares: float,
        price: float,
        cost_usd: float,
        timestamp: datetime,
        market_daily_volume: float = None,
        was_contrarian: bool = False,
        impact_ratio: float = None
    ) -> None:
        """Insert a new trade with advanced metrics"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute("""
                    INSERT INTO trades (
                        tx_hash, wallet_address, market_id, direction,
                        shares, price, cost_usd, timestamp,
                        market_daily_volume, was_contrarian, impact_ratio
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (tx_hash, wallet_address, market_id, direction, shares, price, cost_usd,
                      timestamp, market_daily_volume, was_contrarian, impact_ratio))
                await db.commit()
            except aiosqlite.IntegrityError:
                pass  # Trade already exists

    async def get_trades_by_wallet(self, wallet_address: str) -> List[Dict[str, Any]]:
        """Get all trades for a wallet"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM trades WHERE wallet_address = ? ORDER BY timestamp DESC",
                (wallet_address,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_trades_by_market(self, market_id: str) -> List[Dict[str, Any]]:
        """Get all trades for a market"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM trades WHERE market_id = ? ORDER BY timestamp DESC",
                (market_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_recent_trades(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get most recent trades"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM trades ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_trade_count(self) -> int:
        """Get total number of trades indexed"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT COUNT(*) FROM trades") as cursor:
                result = await cursor.fetchone()
                return result[0] if result else 0

    # ==================== MARKET OPERATIONS ====================

    async def insert_market(
        self,
        market_id: str,
        question: str,
        category: str = 'other',
        outcome: str = None,
        resolved_at: datetime = None,
        polymarket_url: str = None,
        total_volume: float = None,
        final_yes_price: float = None,
        final_no_price: float = None
    ) -> None:
        """Insert or update a market with category"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO markets (
                    market_id, question, category, outcome, resolved_at,
                    polymarket_url, total_volume, final_yes_price, final_no_price
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(market_id) DO UPDATE SET
                    question = excluded.question,
                    category = excluded.category,
                    outcome = excluded.outcome,
                    resolved_at = excluded.resolved_at,
                    polymarket_url = excluded.polymarket_url,
                    total_volume = excluded.total_volume,
                    final_yes_price = excluded.final_yes_price,
                    final_no_price = excluded.final_no_price
            """, (market_id, question, category, outcome, resolved_at,
                  polymarket_url, total_volume, final_yes_price, final_no_price))
            await db.commit()

    async def get_market(self, market_id: str) -> Optional[Dict[str, Any]]:
        """Get market by ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM markets WHERE market_id = ?", (market_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def update_market_outcome(
        self,
        market_id: str,
        outcome: str,
        resolved_at: datetime = None,
        final_yes_price: float = None,
        final_no_price: float = None
    ) -> None:
        """Update market resolution outcome"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE markets
                SET outcome = ?, resolved_at = ?, final_yes_price = ?, final_no_price = ?
                WHERE market_id = ?
            """, (outcome, resolved_at or datetime.now(), final_yes_price, final_no_price, market_id))
            await db.commit()

    async def get_unresolved_markets(self) -> List[Dict[str, Any]]:
        """Get all unresolved markets"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM markets WHERE outcome IS NULL"
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def get_markets_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get all markets in a category"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM markets WHERE category = ?",
                (category,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    # ==================== CLUSTER OPERATIONS ====================

    async def insert_cluster(
        self,
        cluster_id: str,
        wallet_count: int = 0,
        combined_trades: int = 0,
        combined_wins: int = 0,
        combined_win_rate: float = 0,
        combined_volume_usd: float = 0,
        common_funding_source: str = None
    ) -> None:
        """Insert or update a cluster"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO clusters (
                    cluster_id, wallet_count, combined_trades, combined_wins,
                    combined_win_rate, combined_volume_usd, common_funding_source,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(cluster_id) DO UPDATE SET
                    wallet_count = excluded.wallet_count,
                    combined_trades = excluded.combined_trades,
                    combined_wins = excluded.combined_wins,
                    combined_win_rate = excluded.combined_win_rate,
                    combined_volume_usd = excluded.combined_volume_usd,
                    common_funding_source = excluded.common_funding_source,
                    updated_at = excluded.updated_at
            """, (cluster_id, wallet_count, combined_trades, combined_wins,
                  combined_win_rate, combined_volume_usd, common_funding_source,
                  datetime.now(), datetime.now()))
            await db.commit()

    async def get_cluster(self, cluster_id: str) -> Optional[Dict[str, Any]]:
        """Get cluster by ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM clusters WHERE cluster_id = ?",
                (cluster_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def get_all_clusters(self) -> List[Dict[str, Any]]:
        """Get all clusters"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM clusters ORDER BY combined_win_rate DESC"
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    # ==================== FUNDING FLOW OPERATIONS ====================

    async def insert_funding_flow(
        self,
        from_address: str,
        to_address: str,
        amount_usd: float,
        tx_hash: str,
        timestamp: datetime,
        source_type: str = 'eoa'
    ) -> None:
        """Insert a funding flow record"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO funding_flows (
                    from_address, to_address, amount_usd, tx_hash, timestamp, source_type
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (from_address, to_address, amount_usd, tx_hash, timestamp, source_type))
            await db.commit()

    async def get_funding_sources(self, wallet_address: str) -> List[Dict[str, Any]]:
        """Get all funding sources for a wallet"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM funding_flows WHERE to_address = ? ORDER BY timestamp DESC",
                (wallet_address,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    # ==================== CATEGORY PERFORMANCE OPERATIONS ====================

    async def upsert_wallet_category(
        self,
        wallet_address: str,
        category: str,
        trades: int = 0,
        wins: int = 0,
        volume_usd: float = 0,
        profit_usd: float = 0
    ) -> None:
        """Insert or update wallet category performance"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO wallet_categories (
                    wallet_address, category, trades, wins, volume_usd, profit_usd
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(wallet_address, category) DO UPDATE SET
                    trades = excluded.trades,
                    wins = excluded.wins,
                    volume_usd = excluded.volume_usd,
                    profit_usd = excluded.profit_usd
            """, (wallet_address, category, trades, wins, volume_usd, profit_usd))
            await db.commit()

    async def get_wallet_categories(self, wallet_address: str) -> List[Dict[str, Any]]:
        """Get category breakdown for a wallet"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM wallet_categories WHERE wallet_address = ?",
                (wallet_address,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    # ==================== POSITION OPERATIONS ====================

    async def upsert_position(
        self,
        wallet_address: str,
        market_id: str,
        direction: str,
        shares: float,
        avg_entry_price: float,
        current_value_usd: float = None,
        unrealized_pnl: float = None
    ) -> None:
        """Insert or update a position"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("""
                SELECT id FROM positions
                WHERE wallet_address = ? AND market_id = ? AND direction = ?
            """, (wallet_address, market_id, direction)) as cursor:
                existing = await cursor.fetchone()

            if existing:
                await db.execute("""
                    UPDATE positions
                    SET shares = ?, avg_entry_price = ?,
                        current_value_usd = ?, unrealized_pnl = ?
                    WHERE wallet_address = ? AND market_id = ? AND direction = ?
                """, (shares, avg_entry_price, current_value_usd, unrealized_pnl,
                      wallet_address, market_id, direction))
            else:
                await db.execute("""
                    INSERT INTO positions (
                        wallet_address, market_id, direction, shares,
                        avg_entry_price, current_value_usd, unrealized_pnl
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (wallet_address, market_id, direction, shares,
                      avg_entry_price, current_value_usd, unrealized_pnl))

            await db.commit()

    async def get_positions_by_wallet(self, wallet_address: str) -> List[Dict[str, Any]]:
        """Get all positions for a wallet"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM positions WHERE wallet_address = ?",
                (wallet_address,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def delete_position(self, position_id: int) -> None:
        """Delete a position"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM positions WHERE id = ?", (position_id,))
            await db.commit()

    # ==================== UTILITY OPERATIONS ====================

    async def get_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        async with aiosqlite.connect(self.db_path) as db:
            stats = {}

            async with db.execute("SELECT COUNT(*) FROM wallets") as cursor:
                result = await cursor.fetchone()
                stats['total_wallets'] = result[0] if result else 0

            async with db.execute("SELECT COUNT(*) FROM wallets WHERE is_tracked = TRUE") as cursor:
                result = await cursor.fetchone()
                stats['tracked_wallets'] = result[0] if result else 0

            async with db.execute("SELECT COUNT(*) FROM trades") as cursor:
                result = await cursor.fetchone()
                stats['total_trades'] = result[0] if result else 0

            async with db.execute("SELECT COUNT(*) FROM markets") as cursor:
                result = await cursor.fetchone()
                stats['total_markets'] = result[0] if result else 0

            async with db.execute("SELECT COUNT(*) FROM positions") as cursor:
                result = await cursor.fetchone()
                stats['active_positions'] = result[0] if result else 0

            async with db.execute("SELECT COUNT(*) FROM clusters") as cursor:
                result = await cursor.fetchone()
                stats['total_clusters'] = result[0] if result else 0

            return stats

    async def clear_all_data(self) -> None:
        """Clear all data from database"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM wallet_categories")
            await db.execute("DELETE FROM funding_flows")
            await db.execute("DELETE FROM clusters")
            await db.execute("DELETE FROM positions")
            await db.execute("DELETE FROM trades")
            await db.execute("DELETE FROM markets")
            await db.execute("DELETE FROM wallets")
            await db.commit()
