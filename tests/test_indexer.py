"""Test blockchain indexer"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.indexer import PolymarketIndexer
from src.database import Database


async def test_indexer():
    """Test indexer with a small sample of recent blocks"""
    print("🔧 Initializing indexer...")

    # Initialize database
    db = Database()
    await db.initialize()

    # Create indexer
    indexer = PolymarketIndexer()

    # Get current block
    current_block = indexer.get_current_block()
    print(f"\n📊 Current Polygon block: {current_block:,}")

    # Test fetching last 1 day of trades
    print("\n🔍 Testing: Fetch last 1 day of trades...")
    trades_count = await indexer.index_trades(days_back=1)

    # Show stats
    print("\n📈 Database Statistics:")
    stats = await db.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value:,}")

    # Show some sample wallets
    if stats['total_wallets'] > 0:
        print("\n👛 Sample Wallets:")
        wallets = await db.get_all_wallets()
        for wallet in wallets[:5]:
            print(f"  {wallet['address'][:10]}... - {wallet['total_trades']} trades")

    # Show some sample trades
    if stats['total_trades'] > 0:
        print("\n💰 Recent Trades:")
        recent_trades = await db.get_recent_trades(limit=5)
        for trade in recent_trades:
            print(f"  {trade['wallet_address'][:10]}... - {trade['direction']} {trade['shares']:.2f} @ ${trade['price']:.3f}")

    print("\n✅ Indexer test complete!")


if __name__ == "__main__":
    asyncio.run(test_indexer())
