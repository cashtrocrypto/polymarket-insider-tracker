"""Enhanced wallet analyzer with category performance tracking"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from collections import defaultdict
from src.database import Database
from src.markets import MarketCategorizer


class WalletAnalyzer:
    """Analyzes wallet trading performance with advanced metrics"""

    def __init__(self):
        self.db = Database()
        self.categorizer = MarketCategorizer()

    async def analyze_wallet(self, wallet_address: str) -> Dict[str, Any]:
        """
        Analyze a single wallet and calculate all metrics including advanced ones
        """
        trades = await self.db.get_trades_by_wallet(wallet_address)

        if not trades:
            return self._empty_metrics()

        # Group trades by market
        positions_by_market = defaultdict(list)
        for trade in trades:
            positions_by_market[trade['market_id']].append(trade)

        # Calculate basic metrics
        total_trades = len(trades)
        total_volume_usd = sum(trade['cost_usd'] for trade in trades)
        markets_traded = len(positions_by_market)

        # Calculate wins, losses, and profit
        wins = 0
        losses = 0
        total_profit = 0
        total_loss = 0
        position_sizes = []

        # Advanced metrics
        contrarian_wins = 0
        contrarian_total = 0
        high_impact_wins = 0
        high_impact_total = 0

        for market_id, market_trades in positions_by_market.items():
            market = await self.db.get_market(market_id)

            position = self._calculate_position(market_trades)
            position_sizes.append(abs(position['cost']))

            # Track contrarian bets
            for trade in market_trades:
                if trade.get('was_contrarian'):
                    contrarian_total += 1

            # Track high-impact bets
            for trade in market_trades:
                if trade.get('impact_ratio', 0) > 0.05:  # >5% of daily volume
                    high_impact_total += 1

            # If market is resolved, calculate P&L
            if market and market['outcome']:
                pnl = self._calculate_pnl(position, market['outcome'])

                if pnl > 0:
                    wins += 1
                    total_profit += pnl

                    # Count contrarian wins
                    if any(t.get('was_contrarian') for t in market_trades):
                        contrarian_wins += 1

                    # Count high-impact wins
                    if any(t.get('impact_ratio', 0) > 0.05 for t in market_trades):
                        high_impact_wins += 1

                elif pnl < 0:
                    losses += 1
                    total_loss += abs(pnl)

        # Calculate derived metrics
        resolved_trades = wins + losses
        win_rate = wins / resolved_trades if resolved_trades > 0 else 0

        # Profit factor = total wins / total losses
        if total_loss > 0:
            profit_factor = total_profit / total_loss
        else:
            profit_factor = total_profit if total_profit > 0 else 1.0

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
            'markets_traded': markets_traded,
            'contrarian_wins': contrarian_wins,
            'contrarian_total': contrarian_total,
            'high_impact_wins': high_impact_wins,
            'high_impact_total': high_impact_total
        }

    def _empty_metrics(self) -> Dict[str, Any]:
        """Return empty metrics dict"""
        return {
            'total_trades': 0,
            'wins': 0,
            'losses': 0,
            'win_rate': 0,
            'total_volume_usd': 0,
            'profit_usd': 0,
            'profit_factor': 0,
            'avg_position_size': 0,
            'markets_traded': 0,
            'contrarian_wins': 0,
            'contrarian_total': 0,
            'high_impact_wins': 0,
            'high_impact_total': 0
        }

    def _calculate_position(self, trades: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate net position from list of trades"""
        buys = [t for t in trades if t['direction'] == 'BUY']
        sells = [t for t in trades if t['direction'] == 'SELL']

        total_bought = sum(t['shares'] for t in buys)
        total_sold = sum(t['shares'] for t in sells)
        net_shares = total_bought - total_sold

        buy_cost = sum(t['cost_usd'] for t in buys)
        sell_proceeds = sum(t['cost_usd'] for t in sells)
        net_cost = buy_cost - sell_proceeds

        if net_shares > 0:
            direction = 'YES'
            avg_price = net_cost / net_shares if net_shares > 0 else 0
        elif net_shares < 0:
            direction = 'NO'
            avg_price = abs(net_cost / net_shares) if net_shares != 0 else 0
        else:
            direction = None
            avg_price = 0

        return {
            'direction': direction,
            'shares': abs(net_shares),
            'cost': abs(net_cost),
            'avg_price': avg_price
        }

    def _calculate_pnl(self, position: Dict[str, Any], outcome: str) -> float:
        """Calculate P&L for a position given market outcome"""
        if not position['direction']:
            return 0

        if position['direction'] == outcome:
            payout = position['shares'] * 1.0
            pnl = payout - position['cost']
        else:
            pnl = -position['cost']

        return pnl

    async def analyze_category_performance(self, wallet_address: str) -> Dict[str, Dict[str, Any]]:
        """
        Analyze wallet performance broken down by market category

        Returns:
            Dict mapping category to performance metrics
        """
        trades = await self.db.get_trades_by_wallet(wallet_address)

        if not trades:
            return {}

        # Group trades by market category
        trades_by_category = defaultdict(list)

        for trade in trades:
            market = await self.db.get_market(trade['market_id'])
            if market:
                category = market.get('category', 'other')
                trades_by_category[category].append(trade)

        # Calculate metrics per category
        category_performance = {}

        for category, category_trades in trades_by_category.items():
            # Group by market to calculate wins/losses
            markets = defaultdict(list)
            for trade in category_trades:
                markets[trade['market_id']].append(trade)

            wins = 0
            losses = 0
            volume = sum(t['cost_usd'] for t in category_trades)
            profit = 0.0

            for market_id, market_trades in markets.items():
                market = await self.db.get_market(market_id)
                if market and market['outcome']:
                    position = self._calculate_position(market_trades)
                    pnl = self._calculate_pnl(position, market['outcome'])

                    if pnl > 0:
                        wins += 1
                        profit += pnl
                    elif pnl < 0:
                        losses += 1
                        profit += pnl

            category_performance[category] = {
                'trades': len(category_trades),
                'wins': wins,
                'losses': losses,
                'volume_usd': volume,
                'profit_usd': profit,
                'win_rate': wins / (wins + losses) if (wins + losses) > 0 else 0
            }

        return category_performance

    async def update_wallet_metrics(self, wallet_address: str) -> None:
        """Analyze wallet and update its metrics in the database"""
        print(f"🔍 Analyzing wallet {wallet_address[:10]}...")

        # Calculate all metrics
        metrics = await self.analyze_wallet(wallet_address)

        # Update wallet record
        await self.db.update_wallet_metrics(
            address=wallet_address,
            total_trades=metrics['total_trades'],
            wins=metrics['wins'],
            losses=metrics['losses'],
            win_rate=metrics['win_rate'],
            total_volume_usd=metrics['total_volume_usd'],
            profit_usd=metrics['profit_usd'],
            profit_factor=metrics['profit_factor'],
            contrarian_wins=metrics['contrarian_wins'],
            contrarian_total=metrics['contrarian_total'],
            high_impact_wins=metrics['high_impact_wins'],
            high_impact_total=metrics['high_impact_total'],
            last_analyzed=datetime.now()
        )

        # Update category performance
        category_perf = await self.analyze_category_performance(wallet_address)
        for category, stats in category_perf.items():
            await self.db.upsert_wallet_category(
                wallet_address=wallet_address,
                category=category,
                trades=stats['trades'],
                wins=stats['wins'],
                volume_usd=stats['volume_usd'],
                profit_usd=stats['profit_usd']
            )

        print(f"  ✅ Trades: {metrics['total_trades']}, Win Rate: {metrics['win_rate']:.1%}, "
              f"Profit: ${metrics['profit_usd']:.2f}, PF: {metrics['profit_factor']:.2f}")

    async def analyze_all_wallets(self, min_trades: int = 1) -> int:
        """Analyze all wallets in the database and update their metrics"""
        print("📊 Analyzing all wallets...")

        wallets = await self.db.get_all_wallets()

        analyzed_count = 0
        for wallet in wallets:
            if wallet['total_trades'] < min_trades:
                continue

            await self.update_wallet_metrics(wallet['address'])
            analyzed_count += 1

        print(f"✅ Analyzed {analyzed_count} wallets")
        return analyzed_count

    async def get_wallet_summary(self, wallet_address: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive summary for a wallet"""
        wallet = await self.db.get_wallet(wallet_address)
        if not wallet:
            return None

        # Get recent trades
        recent_trades = await self.db.get_trades_by_wallet(wallet_address)
        recent_trades = sorted(recent_trades, key=lambda x: x['timestamp'], reverse=True)[:10]

        # Get active positions
        positions = await self.db.get_positions_by_wallet(wallet_address)

        # Get category breakdown
        category_performance = await self.analyze_category_performance(wallet_address)

        return {
            'wallet': wallet,
            'recent_trades': recent_trades,
            'active_positions': positions,
            'category_performance': category_performance
        }

    async def calculate_position_metrics(self, wallet_address: str) -> List[Dict[str, Any]]:
        """Calculate current positions and unrealized P&L for a wallet"""
        trades = await self.db.get_trades_by_wallet(wallet_address)

        positions_by_market = defaultdict(list)
        for trade in trades:
            positions_by_market[trade['market_id']].append(trade)

        positions = []

        for market_id, market_trades in positions_by_market.items():
            position = self._calculate_position(market_trades)

            if not position['direction'] or position['shares'] == 0:
                continue

            market = await self.db.get_market(market_id)

            positions.append({
                'market_id': market_id,
                'market_question': market['question'] if market else 'Unknown',
                'market_category': market.get('category', 'other') if market else 'other',
                'direction': position['direction'],
                'shares': position['shares'],
                'avg_entry_price': position['avg_price'],
                'cost_usd': position['cost'],
                'unrealized_pnl': None
            })

        return positions

    async def get_top_performers(self, limit: int = 50, min_trades: int = 10) -> List[Dict[str, Any]]:
        """Get top performing wallets by win rate and profit"""
        wallets = await self.db.get_all_wallets()

        qualified_wallets = [
            w for w in wallets
            if w['total_trades'] >= min_trades and (w['wins'] + w['losses']) > 0
        ]

        qualified_wallets.sort(
            key=lambda w: (w['win_rate'], w['profit_usd']),
            reverse=True
        )

        return qualified_wallets[:limit]

    async def get_category_specialists(self, category: str, min_trades: int = 5) -> List[Dict[str, Any]]:
        """
        Find wallets that specialize in a specific category

        Returns wallets sorted by performance in that category
        """
        # This would query wallet_categories table
        # For now, analyze all wallets
        all_wallets = await self.db.get_all_wallets()

        specialists = []

        for wallet in all_wallets:
            cat_perf = await self.db.get_wallet_categories(wallet['address'])
            for cat in cat_perf:
                if cat['category'] == category and cat['trades'] >= min_trades:
                    specialists.append({
                        'address': wallet['address'],
                        'category_trades': cat['trades'],
                        'category_wins': cat['wins'],
                        'category_profit': cat['profit_usd'],
                        'category_win_rate': cat['wins'] / cat['trades'] if cat['trades'] > 0 else 0
                    })

        specialists.sort(key=lambda x: (x['category_win_rate'], x['category_profit']), reverse=True)

        return specialists
