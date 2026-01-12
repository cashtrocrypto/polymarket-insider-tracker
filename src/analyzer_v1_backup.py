"""Wallet analyzer - calculates trading metrics for Polymarket wallets"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from collections import defaultdict
from src.database import Database


class WalletAnalyzer:
    """Analyzes wallet trading performance and calculates metrics"""

    def __init__(self):
        self.db = Database()

    async def analyze_wallet(self, wallet_address: str) -> Dict[str, Any]:
        """
        Analyze a single wallet and calculate all metrics

        Returns:
            Dict with calculated metrics:
            - total_trades
            - wins
            - losses
            - win_rate
            - total_volume_usd
            - profit_usd
            - profit_factor
            - avg_position_size
            - markets_traded
        """
        # Get all trades for this wallet
        trades = await self.db.get_trades_by_wallet(wallet_address)

        if not trades:
            return {
                'total_trades': 0,
                'wins': 0,
                'losses': 0,
                'win_rate': 0,
                'total_volume_usd': 0,
                'profit_usd': 0,
                'profit_factor': 0,
                'avg_position_size': 0,
                'markets_traded': 0
            }

        # Group trades by market
        positions_by_market = defaultdict(list)
        for trade in trades:
            positions_by_market[trade['market_id']].append(trade)

        # Calculate metrics
        total_trades = len(trades)
        total_volume_usd = sum(trade['cost_usd'] for trade in trades)
        markets_traded = len(positions_by_market)

        # Calculate wins, losses, and profit
        wins = 0
        losses = 0
        total_profit = 0
        total_loss = 0
        position_sizes = []

        for market_id, market_trades in positions_by_market.items():
            # Get market outcome
            market = await self.db.get_market(market_id)

            # Calculate position for this market
            position = self._calculate_position(market_trades)
            position_sizes.append(abs(position['cost']))

            # If market is resolved, calculate P&L
            if market and market['outcome']:
                pnl = self._calculate_pnl(position, market['outcome'])

                if pnl > 0:
                    wins += 1
                    total_profit += pnl
                elif pnl < 0:
                    losses += 1
                    total_loss += abs(pnl)
                # pnl == 0 means no position or break-even (don't count as win or loss)

        # Calculate derived metrics
        resolved_trades = wins + losses
        win_rate = wins / resolved_trades if resolved_trades > 0 else 0
        profit_factor = total_profit / total_loss if total_loss > 0 else (total_profit if total_profit > 0 else 0)
        profit_usd = total_profit - total_loss
        avg_position_size = sum(position_sizes) / len(position_sizes) if position_sizes else 0

        return {
            'total_trades': total_trades,
            'wins': wins,
            'losses': losses,
            'win_rate': win_rate,
            'total_volume_usd': total_volume_usd,
            'profit_usd': profit_usd,
            'profit_factor': profit_factor,
            'avg_position_size': avg_position_size,
            'markets_traded': markets_traded
        }

    def _calculate_position(self, trades: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate net position from list of trades

        Returns:
            Dict with:
            - direction: 'YES', 'NO', or None
            - shares: net shares held
            - cost: total cost basis
            - avg_price: average entry price
        """
        # Separate buys and sells
        buys = [t for t in trades if t['direction'] == 'BUY']
        sells = [t for t in trades if t['direction'] == 'SELL']

        # Calculate net position
        total_bought = sum(t['shares'] for t in buys)
        total_sold = sum(t['shares'] for t in sells)
        net_shares = total_bought - total_sold

        # Calculate cost basis
        buy_cost = sum(t['cost_usd'] for t in buys)
        sell_proceeds = sum(t['cost_usd'] for t in sells)
        net_cost = buy_cost - sell_proceeds

        # Determine direction and average price
        if net_shares > 0:
            # Net long position
            direction = 'YES'
            avg_price = net_cost / net_shares if net_shares > 0 else 0
        elif net_shares < 0:
            # Net short position (sold more than bought)
            direction = 'NO'
            avg_price = abs(net_cost / net_shares) if net_shares != 0 else 0
        else:
            # No position (fully closed)
            direction = None
            avg_price = 0

        return {
            'direction': direction,
            'shares': abs(net_shares),
            'cost': abs(net_cost),
            'avg_price': avg_price
        }

    def _calculate_pnl(self, position: Dict[str, Any], outcome: str) -> float:
        """
        Calculate P&L for a position given market outcome

        Args:
            position: Position dict from _calculate_position
            outcome: Market outcome ('YES' or 'NO')

        Returns:
            Profit/loss in USD
        """
        if not position['direction']:
            # Position was closed before resolution
            # P&L is already realized in the cost
            return 0

        # For resolved markets:
        # - Winning shares pay $1.00 each
        # - Losing shares pay $0.00

        if position['direction'] == outcome:
            # Won the bet
            payout = position['shares'] * 1.0
            pnl = payout - position['cost']
        else:
            # Lost the bet
            pnl = -position['cost']

        return pnl

    async def update_wallet_metrics(self, wallet_address: str) -> None:
        """
        Analyze wallet and update its metrics in the database
        """
        print(f"🔍 Analyzing wallet {wallet_address[:10]}...")

        metrics = await self.analyze_wallet(wallet_address)

        await self.db.update_wallet_metrics(
            address=wallet_address,
            total_trades=metrics['total_trades'],
            wins=metrics['wins'],
            losses=metrics['losses'],
            win_rate=metrics['win_rate'],
            total_volume_usd=metrics['total_volume_usd'],
            profit_usd=metrics['profit_usd']
        )

        print(f"  ✅ Trades: {metrics['total_trades']}, Win Rate: {metrics['win_rate']:.1%}, Profit: ${metrics['profit_usd']:.2f}")

    async def analyze_all_wallets(self, min_trades: int = 1) -> int:
        """
        Analyze all wallets in the database and update their metrics

        Args:
            min_trades: Only analyze wallets with at least this many trades

        Returns:
            Number of wallets analyzed
        """
        print("📊 Analyzing all wallets...")

        wallets = await self.db.get_all_wallets()

        analyzed_count = 0
        for wallet in wallets:
            # Skip wallets with too few trades
            if wallet['total_trades'] < min_trades:
                continue

            await self.update_wallet_metrics(wallet['address'])
            analyzed_count += 1

        print(f"✅ Analyzed {analyzed_count} wallets")
        return analyzed_count

    async def get_wallet_summary(self, wallet_address: str) -> Optional[Dict[str, Any]]:
        """
        Get comprehensive summary for a wallet

        Returns:
            Dict with wallet metrics and recent activity
        """
        wallet = await self.db.get_wallet(wallet_address)
        if not wallet:
            return None

        # Get recent trades
        recent_trades = await self.db.get_trades_by_wallet(wallet_address)
        recent_trades = sorted(recent_trades, key=lambda x: x['timestamp'], reverse=True)[:10]

        # Get active positions
        positions = await self.db.get_positions_by_wallet(wallet_address)

        return {
            'wallet': wallet,
            'recent_trades': recent_trades,
            'active_positions': positions
        }

    async def calculate_position_metrics(self, wallet_address: str) -> List[Dict[str, Any]]:
        """
        Calculate current positions and unrealized P&L for a wallet

        Returns:
            List of positions with current values
        """
        # Get all trades
        trades = await self.db.get_trades_by_wallet(wallet_address)

        # Group by market
        positions_by_market = defaultdict(list)
        for trade in trades:
            positions_by_market[trade['market_id']].append(trade)

        positions = []

        for market_id, market_trades in positions_by_market.items():
            position = self._calculate_position(market_trades)

            # Skip closed positions
            if not position['direction'] or position['shares'] == 0:
                continue

            # Get market info
            market = await self.db.get_market(market_id)

            # For open positions, we'd need current market price to calculate unrealized P&L
            # For now, we'll just store the position
            positions.append({
                'market_id': market_id,
                'market_question': market['question'] if market else 'Unknown',
                'direction': position['direction'],
                'shares': position['shares'],
                'avg_entry_price': position['avg_price'],
                'cost_usd': position['cost'],
                # Would need live price feed for accurate unrealized P&L
                'unrealized_pnl': None
            })

        return positions

    async def get_top_performers(self, limit: int = 50, min_trades: int = 10) -> List[Dict[str, Any]]:
        """
        Get top performing wallets by win rate and profit

        Args:
            limit: Number of top wallets to return
            min_trades: Minimum trades required to be included

        Returns:
            List of top wallets with metrics
        """
        wallets = await self.db.get_all_wallets()

        # Filter by minimum trades
        qualified_wallets = [
            w for w in wallets
            if w['total_trades'] >= min_trades and (w['wins'] + w['losses']) > 0
        ]

        # Sort by win rate, then by profit
        qualified_wallets.sort(
            key=lambda w: (w['win_rate'], w['profit_usd']),
            reverse=True
        )

        return qualified_wallets[:limit]
