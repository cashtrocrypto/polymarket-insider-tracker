"""Real-time watcher service for monitoring Polymarket trades"""
import asyncio
import time
from datetime import datetime
from typing import Set, Dict, Any, Optional, Callable
from web3 import Web3
import config
from src.database import Database
from src.indexer import PolymarketIndexer


class PolymarketWatcher:
    """Monitors Polymarket for new trades from tracked wallets in real-time"""

    def __init__(self, alert_callback: Optional[Callable] = None):
        """
        Initialize watcher

        Args:
            alert_callback: Function to call when tracked wallet makes a trade
                           Should accept dict with trade data
        """
        self.db = Database()
        self.indexer = PolymarketIndexer()
        self.alert_callback = alert_callback

        # Cache of tracked wallet addresses for fast lookup
        self.tracked_wallets: Set[str] = set()

        # Last processed block
        self.last_block = 0

        # Running state
        self.is_running = False

        print("✅ Watcher initialized")

    async def load_tracked_wallets(self) -> None:
        """Load tracked wallets from database into memory cache"""
        wallets = await self.db.get_tracked_wallets()
        self.tracked_wallets = {w['address'].lower() for w in wallets}
        print(f"📋 Loaded {len(self.tracked_wallets)} tracked wallets")

    async def add_tracked_wallet(self, address: str) -> None:
        """Add a wallet to tracking list"""
        address_lower = address.lower()
        self.tracked_wallets.add(address_lower)
        await self.db.set_wallet_tracked(address, True)
        print(f"➕ Added {address[:10]}... to tracking")

    async def remove_tracked_wallet(self, address: str) -> None:
        """Remove a wallet from tracking list"""
        address_lower = address.lower()
        self.tracked_wallets.discard(address_lower)
        await self.db.set_wallet_tracked(address, False)
        print(f"➖ Removed {address[:10]}... from tracking")

    def is_tracked_wallet(self, address: str) -> bool:
        """Check if a wallet is being tracked"""
        return address.lower() in self.tracked_wallets

    async def process_new_block(self, block_number: int) -> int:
        """
        Process a new block and check for tracked wallet trades

        Returns:
            Number of relevant trades found
        """
        # Fetch events from this block
        events = await self.indexer.fetch_order_filled_events(
            from_block=block_number,
            to_block=block_number
        )

        if not events:
            return 0

        trades_found = 0

        for event in events:
            trade_data = self.indexer.parse_order_filled_event(event)

            # Check if maker or taker is tracked
            maker_tracked = self.is_tracked_wallet(trade_data['maker'])
            taker_tracked = self.is_tracked_wallet(trade_data['taker'])

            if maker_tracked or taker_tracked:
                # Store trade in database
                if maker_tracked:
                    await self.db.insert_trade(
                        tx_hash=f"{trade_data['tx_hash']}_maker",
                        wallet_address=trade_data['maker'],
                        market_id=trade_data['market_id'],
                        direction="SELL",
                        shares=trade_data['shares'],
                        price=trade_data['price'],
                        cost_usd=trade_data['cost_usd'],
                        timestamp=trade_data['timestamp']
                    )

                if taker_tracked:
                    await self.db.insert_trade(
                        tx_hash=f"{trade_data['tx_hash']}_taker",
                        wallet_address=trade_data['taker'],
                        market_id=trade_data['market_id'],
                        direction="BUY",
                        shares=trade_data['shares'],
                        price=trade_data['price'],
                        cost_usd=trade_data['cost_usd'],
                        timestamp=trade_data['timestamp']
                    )

                # Trigger alert
                if self.alert_callback:
                    if maker_tracked:
                        await self._send_alert(trade_data, 'maker')
                        trades_found += 1

                    if taker_tracked:
                        await self._send_alert(trade_data, 'taker')
                        trades_found += 1

        return trades_found

    async def _send_alert(self, trade_data: Dict[str, Any], side: str) -> None:
        """Send alert for a tracked wallet trade"""
        try:
            # Get wallet info
            wallet_address = trade_data['maker'] if side == 'maker' else trade_data['taker']
            wallet = await self.db.get_wallet(wallet_address)

            # Get market info (if available)
            market = await self.db.get_market(trade_data['market_id'])

            # Build alert data
            alert_data = {
                'wallet_address': wallet_address,
                'wallet_stats': wallet,
                'direction': 'SELL' if side == 'maker' else 'BUY',
                'shares': trade_data['shares'],
                'price': trade_data['price'],
                'cost_usd': trade_data['cost_usd'],
                'market_id': trade_data['market_id'],
                'market_question': market['question'] if market else 'Unknown Market',
                'market_url': market['polymarket_url'] if market else None,
                'timestamp': trade_data['timestamp'],
                'tx_hash': trade_data['tx_hash']
            }

            # Call alert callback
            if self.alert_callback:
                await self.alert_callback(alert_data)

        except Exception as e:
            print(f"⚠️  Error sending alert: {e}")

    async def watch_new_blocks(self, poll_interval: int = None) -> None:
        """
        Main watching loop - polls for new blocks and processes them

        Args:
            poll_interval: Seconds between checks (defaults to config value)
        """
        if poll_interval is None:
            poll_interval = config.POLLING_INTERVAL_SECONDS

        # Load tracked wallets
        await self.load_tracked_wallets()

        if not self.tracked_wallets:
            print("⚠️  No wallets being tracked. Add wallets to track before starting watcher.")
            return

        # Get current block to start from
        self.last_block = self.indexer.get_current_block()
        print(f"🔍 Starting watch from block {self.last_block:,}")
        print(f"⏱️  Polling every {poll_interval} seconds")
        print("👀 Watching for trades from tracked wallets...")
        print("Press Ctrl+C to stop\n")

        self.is_running = True

        try:
            while self.is_running:
                current_block = self.indexer.get_current_block()

                # Process any new blocks
                if current_block > self.last_block:
                    blocks_to_process = current_block - self.last_block

                    if blocks_to_process > 100:
                        print(f"⚠️  {blocks_to_process} blocks behind, catching up...")

                    # Process blocks in batches
                    for block in range(self.last_block + 1, current_block + 1):
                        trades = await self.process_new_block(block)

                        if trades > 0:
                            print(f"🔔 Block {block:,}: Found {trades} tracked wallet trade(s)")

                    self.last_block = current_block

                # Wait before next poll
                await asyncio.sleep(poll_interval)

        except KeyboardInterrupt:
            print("\n⏹️  Stopping watcher...")
            self.is_running = False

    async def watch_specific_market(self, market_id: str, poll_interval: int = None) -> None:
        """
        Watch for any trades on a specific market

        Args:
            market_id: Market ID to watch
            poll_interval: Seconds between checks
        """
        if poll_interval is None:
            poll_interval = config.POLLING_INTERVAL_SECONDS

        self.last_block = self.indexer.get_current_block()
        print(f"🔍 Watching market {market_id}")
        print(f"⏱️  Polling every {poll_interval} seconds")
        print("Press Ctrl+C to stop\n")

        self.is_running = True

        try:
            while self.is_running:
                current_block = self.indexer.get_current_block()

                if current_block > self.last_block:
                    # Fetch events from new blocks
                    events = await self.indexer.fetch_order_filled_events(
                        from_block=self.last_block + 1,
                        to_block=current_block
                    )

                    for event in events:
                        trade_data = self.indexer.parse_order_filled_event(event)

                        # Check if it's for our market
                        if trade_data['market_id'] == market_id:
                            print(f"💰 New trade: {trade_data['taker'][:10]}... bought {trade_data['shares']:.2f} @ ${trade_data['price']:.3f}")

                            if self.alert_callback:
                                await self.alert_callback(trade_data)

                    self.last_block = current_block

                await asyncio.sleep(poll_interval)

        except KeyboardInterrupt:
            print("\n⏹️  Stopping watcher...")
            self.is_running = False

    def stop(self) -> None:
        """Stop the watcher"""
        self.is_running = False

    async def get_recent_activity(self, minutes: int = 60) -> Dict[str, Any]:
        """
        Get recent activity summary for tracked wallets

        Args:
            minutes: Look back this many minutes

        Returns:
            Summary of recent trades
        """
        from datetime import timedelta

        cutoff_time = datetime.now() - timedelta(minutes=minutes)

        summary = {
            'time_period_minutes': minutes,
            'tracked_wallets': len(self.tracked_wallets),
            'trades_by_wallet': {},
            'total_trades': 0,
            'total_volume': 0.0
        }

        for wallet_address in self.tracked_wallets:
            trades = await self.db.get_trades_by_wallet(wallet_address)

            recent_trades = [
                t for t in trades
                if datetime.fromisoformat(t['timestamp']) > cutoff_time
            ]

            if recent_trades:
                summary['trades_by_wallet'][wallet_address] = len(recent_trades)
                summary['total_trades'] += len(recent_trades)
                summary['total_volume'] += sum(t['cost_usd'] for t in recent_trades)

        return summary
