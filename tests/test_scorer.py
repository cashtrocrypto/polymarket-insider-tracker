"""Test insider scoring algorithm"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.scorer import InsiderScorer
from src.database import Database


async def test_scorer():
    """Test insider scoring on wallets"""
    print("🔧 Initializing scorer...")

    db = Database()
    await db.initialize()

    scorer = InsiderScorer()

    # Check if we have any data
    stats = await db.get_stats()
    print(f"\n📊 Database Stats:")
    print(f"  Total wallets: {stats['total_wallets']:,}")
    print(f"  Total trades: {stats['total_trades']:,}")

    if stats['total_wallets'] == 0:
        print("\n⚠️  No wallets found. Run test_indexer.py and test_analyzer.py first.")
        return

    # Score all wallets
    print("\n🎯 Scoring all wallets...")
    scored_count = await scorer.score_all_wallets(min_trades=1)

    if scored_count == 0:
        print("\n⚠️  No wallets qualified for scoring (need at least 10 trades with resolved markets)")
        print("Note: Scoring requires market outcome data to calculate wins/losses")
        return

    # Get leaderboard
    print("\n🏆 INSIDER LEADERBOARD")
    print("=" * 80)

    leaderboard = await scorer.get_leaderboard(limit=20, min_score=0)

    if not leaderboard:
        print("No wallets scored yet")
        return

    for rank, wallet in enumerate(leaderboard, 1):
        category = wallet['score_category'].upper()
        score = wallet['insider_score']

        # Emoji based on category
        if category == 'INSIDER':
            emoji = "🔥"
        elif category == 'EDGE':
            emoji = "⭐"
        elif category == 'SKILLED':
            emoji = "💪"
        else:
            emoji = "📊"

        print(f"\n{emoji} #{rank} - Score: {score:.1f} [{category}]")
        print(f"   Address: {wallet['address']}")
        print(f"   Trades: {wallet['total_trades']} | Win Rate: {wallet['win_rate']:.1%} | Profit: ${wallet['profit_usd']:.2f}")

    # Detailed breakdown for top wallet
    if leaderboard:
        print("\n" + "=" * 80)
        print("📋 DETAILED BREAKDOWN - TOP WALLET")
        print("=" * 80)

        top_wallet = leaderboard[0]['address']
        breakdown = await scorer.get_detailed_score_breakdown(top_wallet)

        if breakdown:
            print(f"\nWallet: {breakdown['wallet']['address']}")
            print(f"Category: {breakdown['category'].upper()}")
            print(f"Interpretation: {breakdown['interpretation']}")

            scores = breakdown['scores']
            print(f"\nScore Breakdown:")
            print(f"  Win Rate Score:      {scores['win_rate_score']:6.2f} / 40.0")
            print(f"  Profit Factor Score: {scores['profit_factor_score']:6.2f} / 30.0")
            print(f"  Consistency Score:   {scores['consistency_score']:6.2f} / 15.0")
            print(f"  Timing Score:        {scores['timing_score']:6.2f} / 15.0")
            print(f"  " + "-" * 30)
            print(f"  TOTAL SCORE:         {scores['total_score']:6.2f} / 100.0")

            wallet_info = breakdown['wallet']
            print(f"\nMetrics:")
            print(f"  Total Trades:    {wallet_info['total_trades']}")
            print(f"  Wins:            {wallet_info['wins']}")
            print(f"  Losses:          {wallet_info['losses']}")
            print(f"  Win Rate:        {wallet_info['win_rate']:.1%}")
            print(f"  Total Volume:    ${wallet_info['total_volume_usd']:.2f}")
            print(f"  Profit:          ${wallet_info['profit_usd']:.2f}")

    # Category distribution
    print("\n" + "=" * 80)
    print("📈 SCORE DISTRIBUTION")
    print("=" * 80)

    all_wallets = await db.get_all_wallets()
    categories = {'insider': 0, 'edge': 0, 'skilled': 0, 'normal': 0}

    for wallet in all_wallets:
        if wallet['insider_score'] > 0:
            category = scorer.get_score_category(wallet['insider_score'])
            categories[category] = categories.get(category, 0) + 1

    print(f"\n  🔥 Insider (70+):   {categories['insider']:3d} wallets")
    print(f"  ⭐ Edge (50-70):    {categories['edge']:3d} wallets")
    print(f"  💪 Skilled (30-50): {categories['skilled']:3d} wallets")
    print(f"  📊 Normal (0-30):   {categories['normal']:3d} wallets")

    print("\n✅ Scorer test complete!")


if __name__ == "__main__":
    asyncio.run(test_scorer())
