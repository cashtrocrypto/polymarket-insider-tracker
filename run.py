#!/usr/bin/env python3
"""
Polymarket Insider Tracker - Simple Runner

Usage:
    python3 run.py              # Start continuous monitoring
    python3 run.py --mode scan  # Single scan (good for cron)
    python3 run.py --mode stats # Show statistics
    python3 run.py --debug      # Verbose logging
"""
import asyncio
import argparse
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from datetime import datetime
import time

from src.database import Database
from src.indexer import PolymarketIndexer
from src.analyzer import WalletAnalyzer
from src.scorer import InsiderScorer
from src.watcher import PolymarketWatcher
from src.alerts import AlertSystem
import config

console = Console()


async def initialize_database():
    """Initialize database if needed"""
    db = Database()
    await db.initialize()

    # Check if we have data
    stats = await db.get_stats()
    if stats['total_trades'] == 0:
        return False
    return True


async def run_scan(days_back: int = 1):
    """Run a single scan of recent activity"""
    console.print(Panel.fit("🔍 Running Single Scan", style="bold cyan"))

    db = Database()
    await db.initialize()

    # Index recent trades
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console
    ) as progress:
        task = progress.add_task(f"Indexing last {days_back} day(s)...", total=None)

        indexer = PolymarketIndexer()
        trades_count = await indexer.index_trades(days_back=days_back)

        progress.update(task, completed=True)

    console.print(f"✅ Indexed {trades_count:,} trades", style="green")

    # Analyze and score
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task1 = progress.add_task("Analyzing wallets...", total=None)
        analyzer = WalletAnalyzer()
        await analyzer.analyze_all_wallets(min_trades=1)
        progress.update(task1, completed=True)

        task2 = progress.add_task("Scoring wallets...", total=None)
        scorer = InsiderScorer()
        await scorer.score_all_wallets()
        progress.update(task2, completed=True)

    # Show results
    await show_leaderboard()


async def show_stats():
    """Show database statistics"""
    db = Database()
    await db.initialize()

    stats = await db.get_stats()
    tracked = await db.get_tracked_wallets()

    # Create stats table
    table = Table(title="📊 Tracker Statistics", title_style="bold cyan")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right", style="yellow")

    table.add_row("Total Wallets", f"{stats['total_wallets']:,}")
    table.add_row("Tracked Wallets", f"{stats['tracked_wallets']:,}")
    table.add_row("Total Trades", f"{stats['total_trades']:,}")
    table.add_row("Markets", f"{stats['total_markets']:,}")
    table.add_row("Active Positions", f"{stats['active_positions']:,}")

    console.print(table)

    # Alert config
    alert_system = AlertSystem()
    console.print("\n[bold]Alert Configuration:[/bold]")
    console.print(f"  Discord:  {'✅' if alert_system.discord_webhook_url else '❌'}")
    console.print(f"  Telegram: {'✅' if alert_system.telegram_bot_token else '❌'}")

    if tracked:
        console.print("\n[bold]Top Tracked Wallets:[/bold]")
        for w in tracked[:5]:
            console.print(f"  {w['address'][:12]}... - Score: {w['insider_score']:.1f}")


async def show_leaderboard(limit: int = 10):
    """Display top wallets"""
    scorer = InsiderScorer()
    wallets = await scorer.get_leaderboard(limit=limit, min_score=30)

    if not wallets:
        console.print("⚠️  No high-scoring wallets found yet", style="yellow")
        return

    # Create table
    table = Table(title=f"🏆 Top {len(wallets)} Insider Wallets", title_style="bold cyan")

    table.add_column("#", style="dim", width=3)
    table.add_column("Wallet", style="cyan")
    table.add_column("Score", justify="right", style="bold yellow")
    table.add_column("Win Rate", justify="right", style="green")
    table.add_column("Profit", justify="right", style="green")

    for i, w in enumerate(wallets, 1):
        emoji = "🔥" if w['insider_score'] >= 70 else "⭐" if w['insider_score'] >= 50 else "💪"
        addr = f"{w['address'][:8]}...{w['address'][-4:]}"
        score = f"{emoji} {w['insider_score']:.1f}"
        win_rate = f"{w['win_rate']:.1%}" if w['win_rate'] else "N/A"
        profit = f"${w['profit_usd']:,.0f}"

        table.add_row(str(i), addr, score, win_rate, profit)

    console.print(table)
    console.print("\n[dim]🔥 70+ = Insider | ⭐ 50-70 = Edge | 💪 30-50 = Skilled[/dim]")


async def continuous_monitor():
    """Main monitoring loop with live dashboard"""
    console.print(Panel.fit("👀 Starting Continuous Monitoring", style="bold green"))

    # Initialize
    db = Database()
    await db.initialize()

    # Check if initialized
    has_data = await initialize_database()
    if not has_data:
        console.print("\n⚠️  No data in database. Running initial scan...\n", style="yellow")
        await run_scan(days_back=7)
        console.print()

    # Setup watcher
    alert_system = AlertSystem()

    async def alert_callback(alert_data):
        # Print to console with rich formatting
        score = alert_data.get('wallet_stats', {}).get('insider_score', 0)

        if score >= 70:
            style = "bold red"
            emoji = "🔥"
        elif score >= 50:
            style = "bold yellow"
            emoji = "⭐"
        else:
            style = "bold blue"
            emoji = "💪"

        console.print(f"\n{emoji} [bold]INSIDER ALERT![/bold]", style=style)
        console.print(f"Wallet: {alert_data['wallet_address'][:12]}...")
        console.print(f"Score: {score:.1f}/100")
        console.print(f"Trade: {alert_data['direction']} ${alert_data['cost_usd']:.2f}")
        console.print(f"Market: {alert_data.get('market_question', 'Unknown')[:60]}...")
        console.print()

        # Send to webhooks
        await alert_system.send_alert(alert_data)

    watcher = PolymarketWatcher(alert_callback=alert_callback)

    # Show tracked wallets
    tracked = await db.get_tracked_wallets()

    if not tracked:
        console.print("⚠️  No wallets tracked yet.", style="yellow")
        console.print("\nAuto-tracking top 5 wallets...\n")

        # Auto-track top 5
        scorer = InsiderScorer()
        top_wallets = await scorer.get_leaderboard(limit=5, min_score=50)

        for wallet in top_wallets:
            await db.set_wallet_tracked(wallet['address'], True)
            console.print(f"✅ Tracking {wallet['address'][:12]}... (Score: {wallet['insider_score']:.1f})")

        tracked = await db.get_tracked_wallets()
        console.print()

    console.print(f"[bold green]Monitoring {len(tracked)} wallet(s)[/bold green]")
    for w in tracked[:5]:
        console.print(f"  • {w['address'][:16]}... (Score: {w['insider_score']:.1f})")
    if len(tracked) > 5:
        console.print(f"  ... and {len(tracked) - 5} more")

    console.print(f"\n⏱️  Polling every {config.POLLING_INTERVAL_SECONDS}s")
    console.print("🔔 Alerts: Console", end="")
    if alert_system.discord_webhook_url:
        console.print(" + Discord", end="")
    if alert_system.telegram_bot_token:
        console.print(" + Telegram", end="")
    console.print()
    console.print("\nPress [bold]Ctrl+C[/bold] to stop\n")

    # Start watching
    await watcher.watch_new_blocks(poll_interval=config.POLLING_INTERVAL_SECONDS)


async def main():
    parser = argparse.ArgumentParser(description="Polymarket Insider Tracker")
    parser.add_argument("--mode", choices=["monitor", "scan", "stats"], default="monitor",
                       help="Operation mode (default: monitor)")
    parser.add_argument("--days", type=int, default=1,
                       help="Days to scan in scan mode (default: 1)")
    parser.add_argument("--debug", action="store_true",
                       help="Enable debug logging")

    args = parser.parse_args()

    try:
        if args.mode == "monitor":
            await continuous_monitor()
        elif args.mode == "scan":
            await run_scan(days_back=args.days)
        elif args.mode == "stats":
            await show_stats()

    except KeyboardInterrupt:
        console.print("\n\n⏹️  Stopped by user", style="yellow")
    except Exception as e:
        console.print(f"\n❌ Error: {e}", style="red")
        if args.debug:
            raise


if __name__ == "__main__":
    asyncio.run(main())
