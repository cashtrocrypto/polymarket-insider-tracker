"""Test database operations"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import Database


async def test_database():
    """Test basic database operations"""
    # Use test database
    db = Database(db_path="data/test_tracker.db")

    print("🔧 Initializing database...")
    await db.initialize()

    print("✅ Database initialized")

    # Test wallet operations
    print("\n📊 Testing wallet operations...")
    test_wallet = "0x1234567890abcdef1234567890abcdef12345678"
    await db.insert_wallet(test_wallet)

    wallet = await db.get_wallet(test_wallet)
    print(f"  Created wallet: {wallet['address'][:10]}...")

    await db.update_wallet_metrics(
        test_wallet,
        total_trades=25,
        wins=18,
        losses=7,
        win_rate=0.72,
        insider_score=65.5
    )

    updated_wallet = await db.get_wallet(test_wallet)
    print(f"  Win rate: {updated_wallet['win_rate']:.2%}")
    print(f"  Insider score: {updated_wallet['insider_score']}")

    # Test trade operations
    print("\n💰 Testing trade operations...")
    await db.insert_trade(
        tx_hash="0xabcd1234",
        wallet_address=test_wallet,
        market_id="market_001",
        direction="YES",
        shares=100.0,
        price=0.65,
        cost_usd=65.0,
        timestamp=datetime.now()
    )

    trades = await db.get_trades_by_wallet(test_wallet)
    print(f"  Trades for wallet: {len(trades)}")

    # Test market operations
    print("\n🎯 Testing market operations...")
    await db.insert_market(
        market_id="market_001",
        question="Will Bitcoin hit $100k in 2026?",
        polymarket_url="https://polymarket.com/market/btc-100k"
    )

    market = await db.get_market("market_001")
    print(f"  Market: {market['question'][:50]}...")

    # Test position operations
    print("\n📈 Testing position operations...")
    await db.upsert_position(
        wallet_address=test_wallet,
        market_id="market_001",
        direction="YES",
        shares=100.0,
        avg_entry_price=0.65,
        current_value_usd=70.0,
        unrealized_pnl=5.0
    )

    positions = await db.get_positions_by_wallet(test_wallet)
    print(f"  Positions for wallet: {len(positions)}")

    # Test stats
    print("\n📊 Database statistics:")
    stats = await db.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")

    print("\n✅ All tests passed!")


if __name__ == "__main__":
    asyncio.run(test_database())
