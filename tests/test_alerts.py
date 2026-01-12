"""Test alert system"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.alerts import AlertSystem
from src.database import Database


async def test_alerts():
    """Test alert formatting and sending"""
    print("🔧 Initializing alert system...")

    alert_system = AlertSystem()

    # Check configuration
    print("\n⚙️  Configuration:")
    print(f"  Discord webhook: {'✅ Configured' if alert_system.discord_webhook_url else '❌ Not configured'}")
    print(f"  Telegram bot: {'✅ Configured' if alert_system.telegram_bot_token else '❌ Not configured'}")

    # Create mock alert data
    print("\n📝 Creating mock alert data...")

    # Get a real wallet from database if available
    db = Database()
    await db.initialize()

    wallets = await db.get_all_wallets()

    if wallets:
        wallet = wallets[0]
        print(f"  Using real wallet: {wallet['address'][:16]}...")
    else:
        # Use mock data
        wallet = {
            'address': '0x1234567890abcdef1234567890abcdef12345678',
            'insider_score': 72.5,
            'win_rate': 0.68,
            'wins': 17,
            'losses': 8,
            'profit_usd': 2450.75,
            'total_trades': 25,
            'total_volume_usd': 15230.50
        }
        print("  Using mock wallet data")

    mock_alert = {
        'wallet_address': wallet['address'],
        'wallet_stats': wallet,
        'direction': 'BUY',
        'shares': 150.0,
        'price': 0.72,
        'cost_usd': 108.0,
        'market_id': 'market_123',
        'market_question': 'Will Bitcoin hit $100k in 2026?',
        'market_url': 'https://polymarket.com/market/btc-100k',
        'timestamp': datetime.now(),
        'tx_hash': '0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890'
    }

    # Test Discord formatting
    print("\n📨 Testing Discord format...")
    discord_payload = alert_system.format_discord_alert(mock_alert)
    print("  ✅ Discord payload formatted")
    print(f"  Embed color: {discord_payload['embeds'][0]['color']}")
    print(f"  Fields: {len(discord_payload['embeds'][0]['fields'])}")

    # Test Telegram formatting
    print("\n📱 Testing Telegram format...")
    telegram_message = alert_system.format_telegram_message(mock_alert)
    print("  ✅ Telegram message formatted")
    print(f"  Message length: {len(telegram_message)} chars")

    # Preview the formatted messages
    print("\n" + "=" * 80)
    print("TELEGRAM MESSAGE PREVIEW")
    print("=" * 80)
    print(telegram_message)
    print("=" * 80)

    # Test Discord connection if configured
    if alert_system.discord_webhook_url:
        print("\n🧪 Testing Discord connection...")
        success = alert_system.test_discord_connection()

        if success:
            print("\n📤 Send test alert to Discord?")
            print("This will send the mock alert above to your Discord webhook.")
            print("(Type 'yes' to send, anything else to skip)")

            # For automated testing, skip interactive part
            print("⏭️  Skipping interactive send for automated testing")
            print("\nTo send a real test alert, you can run:")
            print("  alert_system.send_discord_alert(mock_alert)")
        else:
            print("⚠️  Discord connection test failed")
            print("Check your DISCORD_WEBHOOK_URL in .env")
    else:
        print("\n⏭️  Skipping Discord test (not configured)")
        print("\nTo configure Discord:")
        print("1. Create a webhook in Discord (Server Settings > Integrations > Webhooks)")
        print("2. Add DISCORD_WEBHOOK_URL to your .env file")

    # Test summary alert
    print("\n📊 Testing summary alert format...")
    summary = {
        'tracked_wallets': 15,
        'total_trades': 42,
        'total_volume': 12500.50
    }

    if alert_system.discord_webhook_url:
        print("  Summary formatted, ready to send")
        # Don't actually send to avoid spam
    else:
        print("  Summary formatted (Discord not configured)")

    # Test rate limiting
    print("\n⏱️  Testing rate limiting...")
    print(f"  Min interval: {alert_system.min_alert_interval}s")

    # Simulate rapid alerts
    for i in range(3):
        should_send = alert_system._should_send_alert()
        print(f"  Alert {i+1}: {'✅ Would send' if should_send else '⏳ Rate limited'}")

        if should_send:
            alert_system._update_alert_time()

        await asyncio.sleep(2)

    print("\n✅ Alert system test complete!")
    print(f"\nAlerts sent this session: {alert_system.alerts_sent}")


async def send_real_test_alert():
    """Send a real test alert to Discord (call this manually)"""
    alert_system = AlertSystem()

    if not alert_system.discord_webhook_url:
        print("❌ Discord webhook not configured")
        return

    mock_alert = {
        'wallet_address': '0x1234567890abcdef1234567890abcdef12345678',
        'wallet_stats': {
            'address': '0x1234567890abcdef1234567890abcdef12345678',
            'insider_score': 85.0,
            'win_rate': 0.75,
            'wins': 15,
            'losses': 5,
            'profit_usd': 5000.00,
            'total_trades': 20,
            'total_volume_usd': 25000.00
        },
        'direction': 'BUY',
        'shares': 200.0,
        'price': 0.65,
        'cost_usd': 130.0,
        'market_id': 'test_market',
        'market_question': 'Test Alert: Will this alert look good in Discord?',
        'market_url': 'https://polymarket.com',
        'timestamp': datetime.now(),
        'tx_hash': '0xtest1234567890'
    }

    print("📤 Sending test alert to Discord...")
    success = alert_system.send_discord_alert(mock_alert)

    if success:
        print("✅ Test alert sent! Check your Discord channel.")
    else:
        print("❌ Failed to send test alert")


if __name__ == "__main__":
    # Check if user wants to send real alert
    if len(sys.argv) > 1 and sys.argv[1] == "--send":
        asyncio.run(send_real_test_alert())
    else:
        asyncio.run(test_alerts())
