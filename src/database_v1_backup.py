"""Database operations for Polymarket Tracker using SQLite"""
import aiosqlite
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path
import config


class Database:
    """Async SQLite database manager for Polymarket Tracker"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or config.DB_PATH

    async def initialize(self):
        """Initialize database and create tables if they don't exist"""
        async with aiosqlite.connect(self.db_path) as db:
            # Wallets table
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
                    insider_score REAL DEFAULT 0,
                    is_tracked BOOLEAN DEFAULT FALSE
                )
            """)

            # Trades table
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
                    FOREIGN KEY (wallet_address) REFERENCES wallets(address)
                )
            """)

            # Markets table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS markets (
                    market_id TEXT PRIMARY KEY,
                    question TEXT,
                    outcome TEXT,
                    resolved_at TIMESTAMP,
                    polymarket_url TEXT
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

            # Create indexes for performance
            await db.execute("CREATE INDEX IF NOT EXISTS idx_trades_wallet ON trades(wallet_address)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_trades_market ON trades(market_id)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_trades_timestamp ON trades(timestamp)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_wallets_score ON wallets(insider_score DESC)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_wallets_tracked ON wallets(is_tracked)")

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
                return dict(row) if row else None

    async def update_wallet_metrics(
        self,
        address: str,
        total_trades: int = None,
        wins: int = None,
        losses: int = None,
        total_volume_usd: float = None,
        profit_usd: float = None,
        win_rate: float = None,
        insider_score: float = None
    ) -> None:
        """Update wallet metrics"""
        updates = []
        params = []

        if total_trades is not None:
            updates.append("total_trades = ?")
            params.append(total_trades)
        if wins is not None:
            updates.append("wins = ?")
            params.append(wins)
        if losses is not None:
            updates.append("losses = ?")
            params.append(losses)
        if total_volume_usd is not None:
            updates.append("total_volume_usd = ?")
            params.append(total_volume_usd)
        if profit_usd is not None:
            updates.append("profit_usd = ?")
            params.append(profit_usd)
        if win_rate is not None:
            updates.append("win_rate = ?")
            params.append(win_rate)
        if insider_score is not None:
            updates.append("insider_score = ?")
            params.append(insider_score)

        if not updates:
            return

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
        timestamp: datetime
    ) -> None:
        """Insert a new trade"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute("""
                    INSERT INTO trades (
                        tx_hash, wallet_address, market_id, direction,
                        shares, price, cost_usd, timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (tx_hash, wallet_address, market_id, direction, shares, price, cost_usd, timestamp))
                await db.commit()
            except aiosqlite.IntegrityError:
                # Trade already exists (duplicate tx_hash)
                pass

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
        outcome: str = None,
        resolved_at: datetime = None,
        polymarket_url: str = None
    ) -> None:
        """Insert or update a market"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO markets (market_id, question, outcome, resolved_at, polymarket_url)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(market_id) DO UPDATE SET
                    question = excluded.question,
                    outcome = excluded.outcome,
                    resolved_at = excluded.resolved_at,
                    polymarket_url = excluded.polymarket_url
            """, (market_id, question, outcome, resolved_at, polymarket_url))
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
        resolved_at: datetime = None
    ) -> None:
        """Update market resolution outcome"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE markets
                SET outcome = ?, resolved_at = ?
                WHERE market_id = ?
            """, (outcome, resolved_at or datetime.now(), market_id))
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
            # Check if position exists
            async with db.execute("""
                SELECT id FROM positions
                WHERE wallet_address = ? AND market_id = ? AND direction = ?
            """, (wallet_address, market_id, direction)) as cursor:
                existing = await cursor.fetchone()

            if existing:
                # Update existing position
                await db.execute("""
                    UPDATE positions
                    SET shares = ?, avg_entry_price = ?,
                        current_value_usd = ?, unrealized_pnl = ?
                    WHERE wallet_address = ? AND market_id = ? AND direction = ?
                """, (shares, avg_entry_price, current_value_usd, unrealized_pnl,
                      wallet_address, market_id, direction))
            else:
                # Insert new position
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
        """Delete a position (e.g., when closed)"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM positions WHERE id = ?", (position_id,))
            await db.commit()

    # ==================== UTILITY OPERATIONS ====================

    async def get_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        async with aiosqlite.connect(self.db_path) as db:
            stats = {}

            # Total wallets
            async with db.execute("SELECT COUNT(*) FROM wallets") as cursor:
                result = await cursor.fetchone()
                stats['total_wallets'] = result[0] if result else 0

            # Tracked wallets
            async with db.execute("SELECT COUNT(*) FROM wallets WHERE is_tracked = TRUE") as cursor:
                result = await cursor.fetchone()
                stats['tracked_wallets'] = result[0] if result else 0

            # Total trades
            async with db.execute("SELECT COUNT(*) FROM trades") as cursor:
                result = await cursor.fetchone()
                stats['total_trades'] = result[0] if result else 0

            # Total markets
            async with db.execute("SELECT COUNT(*) FROM markets") as cursor:
                result = await cursor.fetchone()
                stats['total_markets'] = result[0] if result else 0

            # Active positions
            async with db.execute("SELECT COUNT(*) FROM positions") as cursor:
                result = await cursor.fetchone()
                stats['active_positions'] = result[0] if result else 0

            return stats

    async def clear_all_data(self) -> None:
        """Clear all data from database (for testing/reset)"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM positions")
            await db.execute("DELETE FROM trades")
            await db.execute("DELETE FROM markets")
            await db.execute("DELETE FROM wallets")
            await db.commit()
