"""Test wallet analyzer"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.analyzer import WalletAnalyzer
from src.database import Database


async def test_analyzer():
    """Test analyzer with sample data"""
    print("🔧 Initializing analyzer...")

    db = Database()
    await db.initialize()

    analyzer = WalletAnalyzer()

    # Check if we have any data
    stats = await db.get_stats()
    print(f"\n📊 Database Stats:")
    print(f"  Total wallets: {stats['total_wallets']:,}")
    print(f"  Total trades: {stats['total_trades']:,}")

    if stats['total_wallets'] == 0:
        print("\n⚠️  No wallets found. Run test_indexer.py first to fetch some trades.")
        return

    # Get all wallets
    wallets = await db.get_all_wallets()
    print(f"\n🔍 Analyzing {len(wallets)} wallets...")

    # Analyze all wallets
    analyzed = await analyzer.analyze_all_wallets(min_trades=1)

    # Get top performers
    print("\n🏆 Top Performers (by win rate):")
    top_wallets = await analyzer.get_top_performers(limit=10, min_trades=5)

    if top_wallets:
        for i, wallet in enumerate(top_wallets, 1):
            resolved = wallet['wins'] + wallet['losses']
            print(f"\n  {i}. {wallet['address'][:16]}...")
            print(f"     Trades: {wallet['total_trades']} | Resolved: {resolved}")
            print(f"     Win Rate: {wallet['win_rate']:.1%} ({wallet['wins']}W / {wallet['losses']}L)")
            print(f"     Profit: ${wallet['profit_usd']:.2f}")
            print(f"     Volume: ${wallet['total_volume_usd']:.2f}")
    else:
        print("  No wallets with enough resolved trades yet")
        print("  (Markets need to be resolved to calculate wins/losses)")

    # Show a detailed wallet summary if we have any
    if wallets:
        test_wallet = wallets[0]['address']
        print(f"\n📝 Detailed Summary for {test_wallet[:16]}...")

        summary = await analyzer.get_wallet_summary(test_wallet)

        if summary:
            wallet_info = summary['wallet']
            print(f"\n  Metrics:")
            print(f"    Total Trades: {wallet_info['total_trades']}")
            print(f"    Win Rate: {wallet_info['win_rate']:.1%}")
            print(f"    Profit: ${wallet_info['profit_usd']:.2f}")
            print(f"    Volume: ${wallet_info['total_volume_usd']:.2f}")

            if summary['recent_trades']:
                print(f"\n  Recent Trades:")
                for trade in summary['recent_trades'][:5]:
                    print(f"    {trade['direction']:4s} {trade['shares']:8.2f} shares @ ${trade['price']:.3f} - ${trade['cost_usd']:.2f}")

    print("\n✅ Analyzer test complete!")


if __name__ == "__main__":
    asyncio.run(test_analyzer())
