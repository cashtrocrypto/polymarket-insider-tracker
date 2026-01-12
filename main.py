#!/usr/bin/env python3
"""
Polymarket Insider Tracker - CLI Interface

Track high-performing wallets on Polymarket prediction markets.
"""
import asyncio
import sys
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from datetime import datetime

from src.database import Database
from src.indexer import PolymarketIndexer
from src.analyzer import WalletAnalyzer
from src.scorer import InsiderScorer
from src.watcher import PolymarketWatcher
from src.alerts import AlertSystem

app = typer.Typer(
    name="polymarket-tracker",
    help="Track high-performing wallets on Polymarket prediction markets",
    add_completion=False
)
console = Console()


@app.command()
def init(
    days: int = typer.Option(30, "--days", "-d", help="Number of days to backfill"),
    skip_backfill: bool = typer.Option(False, "--skip-backfill", help="Skip historical data backfill")
):
    """
    Initialize database and optionally backfill historical data

    Example:
        python main.py init --days 30
    """
    async def _init():
        console.print(Panel.fit("🚀 Initializing Polymarket Tracker", style="bold blue"))

        # Initialize database
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Creating database...", total=None)
            db = Database()
            await db.initialize()
            progress.update(task, completed=True)
            console.print("✅ Database initialized", style="green")

        if not skip_backfill:
            # Backfill historical data
            console.print(f"\n📥 Backfilling {days} days of historical data...")
            console.print("This may take several minutes...\n")

            indexer = PolymarketIndexer()
            trades_count = await indexer.index_trades(days_back=days)

            console.print(f"✅ Indexed {trades_count:,} trades", style="green")

            # Analyze wallets
            console.print("\n📊 Analyzing wallets...")
            analyzer = WalletAnalyzer()
            analyzed_count = await analyzer.analyze_all_wallets(min_trades=1)
            console.print(f"✅ Analyzed {analyzed_count:,} wallets", style="green")

            # Score wallets
            console.print("\n🎯 Scoring wallets...")
            scorer = InsiderScorer()
            scored_count = await scorer.score_all_wallets()
            console.print(f"✅ Scored {scored_count:,} wallets", style="green")

            # Show stats
            stats = await db.get_stats()

            console.print("\n" + "=" * 60)
            console.print("📊 Database Statistics", style="bold cyan")
            console.print("=" * 60)
            console.print(f"  Wallets:    {stats['total_wallets']:,}")
            console.print(f"  Trades:     {stats['total_trades']:,}")
            console.print(f"  Markets:    {stats['total_markets']:,}")
            console.print(f"  Positions:  {stats['active_positions']:,}")
            console.print("=" * 60)

        console.print("\n✨ Initialization complete!", style="bold green")
        console.print("\nNext steps:")
        console.print("  • View top wallets: [cyan]python main.py leaderboard[/cyan]")
        console.print("  • Track a wallet:   [cyan]python main.py track <address>[/cyan]")
        console.print("  • Start monitoring: [cyan]python main.py watch[/cyan]")

    asyncio.run(_init())


@app.command()
def leaderboard(
    limit: int = typer.Option(20, "--limit", "-n", help="Number of wallets to show"),
    min_score: float = typer.Option(30.0, "--min-score", "-s", help="Minimum insider score")
):
    """
    Show top insider wallets by score

    Example:
        python main.py leaderboard --limit 10 --min-score 50
    """
    async def _leaderboard():
        scorer = InsiderScorer()
        wallets = await scorer.get_leaderboard(limit=limit, min_score=min_score)

        if not wallets:
            console.print("⚠️  No wallets found with minimum score", style="yellow")
            console.print(f"Try running: [cyan]python main.py analyze[/cyan]")
            return

        # Create table
        table = Table(title=f"🏆 Top {len(wallets)} Insider Wallets", title_style="bold cyan")

        table.add_column("#", style="dim", width=3)
        table.add_column("Address", style="cyan", width=20)
        table.add_column("Score", justify="right", style="bold")
        table.add_column("Category", style="magenta")
        table.add_column("Win Rate", justify="right")
        table.add_column("Profit", justify="right", style="green")
        table.add_column("Trades", justify="right")
        table.add_column("Tracked", justify="center")

        for i, wallet in enumerate(wallets, 1):
            # Category emoji
            category_map = {
                'insider': '🔥 INSIDER',
                'edge': '⭐ EDGE',
                'skilled': '💪 SKILLED',
                'normal': '📊 NORMAL'
            }
            category = category_map.get(wallet['score_category'], wallet['score_category'].upper())

            # Format values
            addr_short = f"{wallet['address'][:8]}...{wallet['address'][-6:]}"
            score = f"{wallet['insider_score']:.1f}"
            win_rate = f"{wallet['win_rate']:.1%}" if wallet['win_rate'] else "N/A"
            profit = f"${wallet['profit_usd']:,.0f}"
            trades = str(wallet['total_trades'])
            tracked = "✓" if wallet.get('is_tracked') else ""

            table.add_row(
                str(i),
                addr_short,
                score,
                category,
                win_rate,
                profit,
                trades,
                tracked
            )

        console.print(table)

        # Show legend
        console.print("\n[dim]Categories:[/dim]")
        console.print("  🔥 INSIDER (70+)  - Probable insider, copy this wallet")
        console.print("  ⭐ EDGE (50-70)   - Likely edge")
        console.print("  💪 SKILLED (30-50) - Skilled trader")

    asyncio.run(_leaderboard())


@app.command()
def track(
    address: str = typer.Argument(..., help="Wallet address to track"),
    show_details: bool = typer.Option(False, "--details", "-d", help="Show detailed breakdown")
):
    """
    Add a wallet to tracking list

    Example:
        python main.py track 0x1234...abcd --details
    """
    async def _track():
        db = Database()
        await db.initialize()

        # Check if wallet exists
        wallet = await db.get_wallet(address)

        if not wallet:
            console.print(f"⚠️  Wallet not found in database", style="yellow")
            console.print(f"This wallet may not have traded on Polymarket yet.")

            # Create wallet entry
            await db.insert_wallet(address)
            wallet = await db.get_wallet(address)
            console.print(f"✅ Created wallet entry", style="green")

        # Set as tracked
        await db.set_wallet_tracked(address, True)
        console.print(f"✅ Now tracking wallet: [cyan]{address}[/cyan]", style="green")

        if show_details and wallet['total_trades'] > 0:
            # Show detailed breakdown
            scorer = InsiderScorer()
            breakdown = await scorer.get_detailed_score_breakdown(address)

            if breakdown:
                console.print("\n" + "=" * 60)
                console.print(f"📊 Wallet Analysis", style="bold cyan")
                console.print("=" * 60)

                scores = breakdown['scores']
                w = breakdown['wallet']

                console.print(f"\nCategory: [bold]{breakdown['category'].upper()}[/bold]")
                console.print(f"Interpretation: {breakdown['interpretation']}")

                console.print(f"\n[bold]Score Breakdown:[/bold]")
                console.print(f"  Win Rate:      {scores['win_rate_score']:6.2f} / 40.0")
                console.print(f"  Profit Factor: {scores['profit_factor_score']:6.2f} / 30.0")
                console.print(f"  Consistency:   {scores['consistency_score']:6.2f} / 15.0")
                console.print(f"  Timing:        {scores['timing_score']:6.2f} / 15.0")
                console.print(f"  {'─' * 30}")
                console.print(f"  [bold]TOTAL:         {scores['total_score']:6.2f} / 100.0[/bold]")

                console.print(f"\n[bold]Metrics:[/bold]")
                console.print(f"  Trades:     {w['total_trades']}")
                console.print(f"  Win Rate:   {w['win_rate']:.1%} ({w['wins']}W / {w['losses']}L)")
                console.print(f"  Profit:     ${w['profit_usd']:,.2f}")
                console.print(f"  Volume:     ${w['total_volume_usd']:,.2f}")

    asyncio.run(_track())


@app.command()
def untrack(
    address: str = typer.Argument(..., help="Wallet address to untrack")
):
    """
    Remove a wallet from tracking list

    Example:
        python main.py untrack 0x1234...abcd
    """
    async def _untrack():
        db = Database()
        await db.initialize()

        await db.set_wallet_tracked(address, False)
        console.print(f"✅ Stopped tracking wallet: [cyan]{address}[/cyan]", style="green")

    asyncio.run(_untrack())


@app.command()
def watch(
    interval: int = typer.Option(30, "--interval", "-i", help="Polling interval in seconds"),
    market: Optional[str] = typer.Option(None, "--market", "-m", help="Watch specific market ID")
):
    """
    Start real-time monitoring for tracked wallets

    Example:
        python main.py watch --interval 30
    """
    async def _watch():
        # Setup alert system
        alert_system = AlertSystem()

        async def alert_callback(alert_data):
            await alert_system.send_alert(alert_data)

        watcher = PolymarketWatcher(alert_callback=alert_callback)

        console.print(Panel.fit("👀 Starting Real-time Monitoring", style="bold blue"))

        if market:
            console.print(f"Watching market: [cyan]{market}[/cyan]")
            await watcher.watch_specific_market(market, poll_interval=interval)
        else:
            # Show tracked wallets
            tracked = await watcher.db.get_tracked_wallets()

            if not tracked:
                console.print("⚠️  No wallets being tracked!", style="yellow")
                console.print("\nAdd wallets to track:")
                console.print("  [cyan]python main.py track <address>[/cyan]")
                return

            console.print(f"\n📋 Tracking [bold]{len(tracked)}[/bold] wallet(s):")
            for w in tracked[:5]:
                console.print(f"  • {w['address'][:16]}... (Score: {w['insider_score']:.1f})")
            if len(tracked) > 5:
                console.print(f"  ... and {len(tracked) - 5} more")

            console.print(f"\n⏱️  Polling every {interval} seconds")
            console.print("🔔 Alerts will be sent to configured channels")
            console.print("\nPress [bold]Ctrl+C[/bold] to stop\n")

            await watcher.watch_new_blocks(poll_interval=interval)

    asyncio.run(_watch())


@app.command()
def analyze(
    min_trades: int = typer.Option(1, "--min-trades", "-m", help="Minimum trades to analyze")
):
    """
    Recalculate all wallet metrics and scores

    Example:
        python main.py analyze --min-trades 10
    """
    async def _analyze():
        console.print(Panel.fit("📊 Analyzing Wallets", style="bold blue"))

        # Analyze wallets
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Calculating metrics...", total=None)
            analyzer = WalletAnalyzer()
            analyzed_count = await analyzer.analyze_all_wallets(min_trades=min_trades)
            progress.update(task, completed=True)

        console.print(f"✅ Analyzed {analyzed_count:,} wallets", style="green")

        # Score wallets
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Calculating scores...", total=None)
            scorer = InsiderScorer()
            scored_count = await scorer.score_all_wallets(min_trades=min_trades)
            progress.update(task, completed=True)

        console.print(f"✅ Scored {scored_count:,} wallets", style="green")

        console.print("\n💡 View results:")
        console.print("  [cyan]python main.py leaderboard[/cyan]")

    asyncio.run(_analyze())


@app.command()
def status():
    """
    Show system status and statistics

    Example:
        python main.py status
    """
    async def _status():
        db = Database()
        await db.initialize()

        stats = await db.get_stats()
        tracked = await db.get_tracked_wallets()

        # Create status panel
        console.print("\n" + "=" * 60)
        console.print("📊 Polymarket Tracker Status", style="bold cyan")
        console.print("=" * 60)

        console.print("\n[bold]Database:[/bold]")
        console.print(f"  Total Wallets:    {stats['total_wallets']:,}")
        console.print(f"  Tracked Wallets:  {stats['tracked_wallets']:,}")
        console.print(f"  Total Trades:     {stats['total_trades']:,}")
        console.print(f"  Markets:          {stats['total_markets']:,}")
        console.print(f"  Active Positions: {stats['active_positions']:,}")

        # Alert configuration
        alert_system = AlertSystem()
        console.print("\n[bold]Alerts:[/bold]")
        console.print(f"  Discord:  {'✅ Configured' if alert_system.discord_webhook_url else '❌ Not configured'}")
        console.print(f"  Telegram: {'✅ Configured' if alert_system.telegram_bot_token else '❌ Not configured'}")

        # Top tracked wallets
        if tracked:
            console.print("\n[bold]Top Tracked Wallets:[/bold]")
            for w in tracked[:5]:
                console.print(f"  • {w['address'][:16]}... - Score: {w['insider_score']:.1f}")
            if len(tracked) > 5:
                console.print(f"  ... and {len(tracked) - 5} more")

        console.print("=" * 60)

    asyncio.run(_status())


@app.command()
def test_alerts():
    """
    Test alert system configuration

    Example:
        python main.py test-alerts
    """
    alert_system = AlertSystem()

    console.print(Panel.fit("🧪 Testing Alert System", style="bold blue"))

    console.print("\n⚙️  Configuration:")
    console.print(f"  Discord:  {'✅ Configured' if alert_system.discord_webhook_url else '❌ Not configured'}")
    console.print(f"  Telegram: {'✅ Configured' if alert_system.telegram_bot_token else '❌ Not configured'}")

    if alert_system.discord_webhook_url:
        console.print("\n🔌 Testing Discord connection...")
        success = alert_system.test_discord_connection()

        if success:
            console.print("✅ Discord webhook is working! Check your channel.", style="green")
        else:
            console.print("❌ Discord webhook test failed", style="red")
    else:
        console.print("\n⚠️  Discord not configured", style="yellow")
        console.print("\nTo configure Discord:")
        console.print("1. Create webhook in Discord (Server Settings > Integrations > Webhooks)")
        console.print("2. Add to .env: DISCORD_WEBHOOK_URL=<your_webhook_url>")


def main():
    """Entry point"""
    app()


if __name__ == "__main__":
    main()
