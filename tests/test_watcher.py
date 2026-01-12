"""Test real-time watcher service"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.watcher import PolymarketWatcher
from src.database import Database


async def mock_alert_callback(alert_data: dict):
    """Mock alert callback that prints to console"""
    print("\n" + "=" * 80)
    print("🔔 ALERT: TRACKED WALLET TRADE DETECTED")
    print("=" * 80)

    wallet = alert_data['wallet_stats']
    if wallet:
        print(f"\n👛 Wallet: {alert_data['wallet_address']}")
        print(f"   Score: {wallet['insider_score']:.1f}")
        print(f"   Win Rate: {wallet['win_rate']:.1%}")
        print(f"   Total Trades: {wallet['total_trades']}")
        print(f"   Profit: ${wallet['profit_usd']:.2f}")
    else:
        print(f"\n👛 Wallet: {alert_data['wallet_address']}")

    print(f"\n💰 Trade:")
    print(f"   Direction: {alert_data['direction']}")
    print(f"   Shares: {alert_data['shares']:.2f}")
    print(f"   Price: ${alert_data['price']:.3f}")
    print(f"   Cost: ${alert_data['cost_usd']:.2f}")

    print(f"\n🎯 Market:")
    print(f"   Question: {alert_data['market_question']}")
    if alert_data['market_url']:
        print(f"   URL: {alert_data['market_url']}")

    print(f"\n⏰ Time: {alert_data['timestamp']}")
    print(f"🔗 TX: {alert_data['tx_hash']}")
    print("=" * 80 + "\n")


async def test_watcher():
    """Test the watcher service"""
    print("🔧 Initializing watcher test...")

    db = Database()
    await db.initialize()

    # Check if we have tracked wallets
    tracked_wallets = await db.get_tracked_wallets()

    if not tracked_wallets:
        print("\n⚠️  No tracked wallets found.")
        print("\nTo test the watcher:")
        print("1. Run test_indexer.py to get some historical data")
        print("2. Run test_scorer.py to score wallets")
        print("3. Manually track a high-scoring wallet:")
        print("   >>> from src.database import Database")
        print("   >>> db = Database()")
        print("   >>> await db.set_wallet_tracked('0x...address...', True)")
        print("\nFor this test, I'll add a sample wallet to tracking...")

        # Get any wallet from the database
        all_wallets = await db.get_all_wallets()
        if all_wallets:
            sample_wallet = all_wallets[0]['address']
            await db.set_wallet_tracked(sample_wallet, True)
            print(f"✅ Added {sample_wallet[:16]}... to tracking for testing")
        else:
            print("❌ No wallets in database. Run test_indexer.py first.")
            return

    # Create watcher with mock alert
    watcher = PolymarketWatcher(alert_callback=mock_alert_callback)

    # Load tracked wallets
    await watcher.load_tracked_wallets()

    print(f"\n✅ Watcher ready")
    print(f"📋 Tracking {len(watcher.tracked_wallets)} wallet(s):")
    for addr in list(watcher.tracked_wallets)[:5]:
        wallet = await db.get_wallet(addr)
        if wallet:
            print(f"   • {addr[:16]}... (Score: {wallet['insider_score']:.1f})")

    # Get recent activity
    print("\n📊 Recent Activity (last 60 minutes):")
    activity = await watcher.get_recent_activity(minutes=60)
    print(f"   Total trades: {activity['total_trades']}")
    print(f"   Total volume: ${activity['total_volume']:.2f}")

    if activity['trades_by_wallet']:
        print(f"   Active wallets:")
        for addr, count in activity['trades_by_wallet'].items():
            print(f"     • {addr[:16]}... - {count} trades")

    print("\n" + "=" * 80)
    print("LIVE MONITORING TEST")
    print("=" * 80)
    print("\nThe watcher will now monitor for new blocks.")
    print("This will poll every 30 seconds and alert on any trades from tracked wallets.")
    print("\nPress Ctrl+C to stop")
    print("\nNote: On Polygon mainnet, blocks arrive every ~2 seconds,")
    print("but trades from your specific tracked wallets may be rare.")
    print("You may not see alerts immediately.\n")

    # Ask user if they want to start watching
    print("Start watching? This will run until you press Ctrl+C.")
    print("(Type 'yes' to start, or anything else to skip)")

    # For automated testing, we'll skip the interactive part
    print("\n⏭️  Skipping live watch for automated testing")
    print("To run live monitoring manually:")
    print("  python tests/test_watcher.py")
    print("  (then type 'yes' when prompted)")

    print("\n✅ Watcher test complete!")


async def run_live_watcher():
    """Run live watcher (called manually)"""
    watcher = PolymarketWatcher(alert_callback=mock_alert_callback)
    await watcher.watch_new_blocks(poll_interval=30)


if __name__ == "__main__":
    # Check if user wants to run live
    if len(sys.argv) > 1 and sys.argv[1] == "--live":
        asyncio.run(run_live_watcher())
    else:
        asyncio.run(test_watcher())
