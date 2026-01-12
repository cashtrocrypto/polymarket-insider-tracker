"""Enhanced insider scoring algorithm with signal multipliers"""
import statistics
from typing import Dict, Any, List
from datetime import datetime, timedelta
import config
from src.database import Database
from src.clustering import WalletClusterer


class InsiderScorer:
    """Scores wallets with advanced signal multipliers and cluster bonuses"""

    def __init__(self):
        self.db = Database()
        self.clusterer = WalletClusterer()

    def calculate_win_rate_score(self, win_rate: float) -> float:
        """Calculate score based on win rate (0-40 points)"""
        if win_rate <= 0.5:
            return 0.0
        score = (win_rate - 0.5) * 200
        return min(40.0, score)

    def calculate_profit_factor_score(self, profit_factor: float) -> float:
        """Calculate score based on profit factor (0-30 points)"""
        if profit_factor <= 1.0:
            return 0.0
        score = (profit_factor - 1.0) * 15
        return min(30.0, score)

    def calculate_consistency_score(self, position_sizes: List[float]) -> float:
        """Calculate score based on bet size consistency (0-15 points)"""
        if not position_sizes or len(position_sizes) < 3:
            return 0.0

        mean_size = statistics.mean(position_sizes)
        if mean_size == 0:
            return 0.0

        std_dev = statistics.stdev(position_sizes)
        coefficient_of_variation = std_dev / mean_size

        if coefficient_of_variation <= 0.2:
            score = 15.0
        elif coefficient_of_variation >= 0.5:
            score = 0.0
        else:
            score = 15.0 * (0.5 - coefficient_of_variation) / 0.3

        return max(0.0, min(15.0, score))

    async def calculate_timing_score(self, wallet_address: str) -> float:
        """Calculate score based on timing of trades (0-15 points)"""
        trades = await self.db.get_trades_by_wallet(wallet_address)

        if not trades:
            return 0.0

        timing_diffs = []

        for trade in trades:
            market = await self.db.get_market(trade['market_id'])

            if market and market['resolved_at']:
                trade_time = trade['timestamp']
                if isinstance(trade_time, str):
                    trade_time = datetime.fromisoformat(trade_time)

                resolved_time = market['resolved_at']
                if isinstance(resolved_time, str):
                    resolved_time = datetime.fromisoformat(resolved_time)

                time_diff = (resolved_time - trade_time).total_seconds() / 3600

                if time_diff > 0:
                    timing_diffs.append(time_diff)

        if not timing_diffs:
            return 0.0

        avg_hours_before_resolution = statistics.mean(timing_diffs)

        if avg_hours_before_resolution <= 1:
            score = 15.0
        elif avg_hours_before_resolution >= 168:
            score = 0.0
        else:
            import math
            score = 15.0 * (1 - (math.log(avg_hours_before_resolution) / math.log(168)))

        return max(0.0, min(15.0, score))

    # ==================== SIGNAL MULTIPLIERS ====================

    def calculate_contrarian_multiplier(self, wallet: Dict[str, Any]) -> float:
        """
        Contrarian score multiplier (0.8x - 1.5x)

        Betting against market consensus and winning = strong insider signal
        """
        contrarian_total = wallet.get('contrarian_total', 0)
        contrarian_wins = wallet.get('contrarian_wins', 0)

        if contrarian_total < 3:
            return 1.0  # Not enough data

        contrarian_win_rate = contrarian_wins / contrarian_total

        # 50% contrarian win rate = 1.0x (still impressive)
        # 70%+ contrarian win rate = 1.5x (very suspicious)
        # <30% = 0.8x (penalty for bad contrarian bets)
        multiplier = 0.8 + (contrarian_win_rate * 0.7)
        return max(0.8, min(1.5, multiplier))

    def calculate_liquidity_impact_multiplier(self, wallet: Dict[str, Any]) -> float:
        """
        Liquidity impact score multiplier (1.0x - 1.4x)

        Large bets on thin markets that win = likely has information
        """
        high_impact_total = wallet.get('high_impact_total', 0)
        high_impact_wins = wallet.get('high_impact_wins', 0)

        if high_impact_total < 2:
            return 1.0  # Not enough data

        impact_win_rate = high_impact_wins / high_impact_total

        # Winning big on illiquid markets = 1.4x max
        multiplier = 1.0 + (impact_win_rate * 0.4)
        return max(1.0, min(1.4, multiplier))

    async def calculate_concentration_multiplier(self, wallet_address: str) -> float:
        """
        Market concentration factor multiplier (0.9x - 1.2x)

        - Specialist (80%+ in one category) = could be domain expert (0.9x)
        - Generalist who wins across categories = more likely insider (1.2x)
        """
        category_performance = await self.db.get_wallet_categories(wallet_address)

        if not category_performance:
            return 1.0

        # Calculate category distribution
        total_trades = sum(cat['trades'] for cat in category_performance)
        if total_trades == 0:
            return 1.0

        category_shares = {cat['category']: cat['trades'] / total_trades
                          for cat in category_performance}

        max_category_share = max(category_shares.values()) if category_shares else 0
        num_categories = len([share for share in category_shares.values() if share > 0.05])

        wallet = await self.db.get_wallet(wallet_address)
        win_rate = wallet.get('win_rate', 0) if wallet else 0

        if max_category_share > 0.8:
            # Specialist - slight penalty (could just be expert)
            return 0.9
        elif num_categories >= 4 and win_rate > 0.6:
            # Generalist with high win rate across categories
            return 1.2
        else:
            return 1.0

    async def calculate_signal_multiplier(self, wallet_address: str) -> float:
        """
        Calculate combined signal multiplier from all advanced signals

        Returns combined multiplier (typically 0.7x - 2.5x range)
        """
        wallet = await self.db.get_wallet(wallet_address)
        if not wallet:
            return 1.0

        contrarian = self.calculate_contrarian_multiplier(wallet)
        liquidity = self.calculate_liquidity_impact_multiplier(wallet)
        concentration = await self.calculate_concentration_multiplier(wallet_address)

        multiplier = contrarian * liquidity * concentration
        return multiplier

    # ==================== MAIN SCORING FUNCTION ====================

    async def calculate_insider_score(self, wallet_address: str) -> Dict[str, float]:
        """
        Calculate comprehensive insider score with multipliers

        Formula:
        base_score = win_rate + profit_factor + consistency + timing (max 100)
        multiplier = contrarian * liquidity * concentration
        cluster_bonus = up to +25 points

        final_score = (base_score * multiplier) + cluster_bonus

        Note: Final score can exceed 100 with multipliers!
        """
        wallet = await self.db.get_wallet(wallet_address)

        if not wallet:
            return self._empty_score()

        # Minimum activity threshold
        if wallet['total_trades'] < config.MIN_TRADES_FOR_SCORING:
            return self._empty_score()

        # Calculate base score components (0-100 points)
        win_rate_score = self.calculate_win_rate_score(wallet['win_rate'])

        # Calculate profit factor
        profit_factor = wallet.get('profit_factor', 1.0)
        profit_factor_score = self.calculate_profit_factor_score(profit_factor)

        # Calculate consistency score
        trades = await self.db.get_trades_by_wallet(wallet_address)
        from collections import defaultdict
        positions_by_market = defaultdict(float)
        for trade in trades:
            positions_by_market[trade['market_id']] += trade['cost_usd']
        position_sizes = list(positions_by_market.values())
        consistency_score = self.calculate_consistency_score(position_sizes)

        # Calculate timing score
        timing_score = await self.calculate_timing_score(wallet_address)

        # Base score (max 100)
        base_score = (
            win_rate_score +
            profit_factor_score +
            consistency_score +
            timing_score
        )

        # Calculate signal multipliers
        multiplier = await self.calculate_signal_multiplier(wallet_address)

        # Calculate cluster bonus
        cluster_bonus = await self.clusterer.calculate_cluster_bonus(wallet_address)

        # Final score (can exceed 100!)
        total_score = (base_score * multiplier) + cluster_bonus

        return {
            'total_score': round(total_score, 2),
            'base_score': round(base_score, 2),
            'win_rate_score': round(win_rate_score, 2),
            'profit_factor_score': round(profit_factor_score, 2),
            'consistency_score': round(consistency_score, 2),
            'timing_score': round(timing_score, 2),
            'signal_multiplier': round(multiplier, 2),
            'cluster_bonus': round(cluster_bonus, 2)
        }

    def _empty_score(self) -> Dict[str, float]:
        """Return empty score dict"""
        return {
            'total_score': 0.0,
            'base_score': 0.0,
            'win_rate_score': 0.0,
            'profit_factor_score': 0.0,
            'consistency_score': 0.0,
            'timing_score': 0.0,
            'signal_multiplier': 1.0,
            'cluster_bonus': 0.0
        }

    async def score_wallet_and_update(self, wallet_address: str) -> float:
        """Calculate insider score and update wallet in database"""
        scores = await self.calculate_insider_score(wallet_address)

        await self.db.update_wallet_metrics(
            address=wallet_address,
            insider_score=scores['total_score']
        )

        return scores['total_score']

    async def score_all_wallets(self, min_trades: int = None) -> int:
        """Score all wallets in the database"""
        if min_trades is None:
            min_trades = config.MIN_TRADES_FOR_SCORING

        print(f"🎯 Scoring all wallets (min {min_trades} trades)...")

        wallets = await self.db.get_all_wallets()

        scored_count = 0
        for wallet in wallets:
            if wallet['total_trades'] < min_trades:
                continue

            scores = await self.calculate_insider_score(wallet['address'])

            await self.db.update_wallet_metrics(
                address=wallet['address'],
                insider_score=scores['total_score']
            )

            if scores['total_score'] > 0:
                multiplier_indicator = ""
                if scores['signal_multiplier'] > 1.1:
                    multiplier_indicator = f" (×{scores['signal_multiplier']:.1f})"
                elif scores['signal_multiplier'] < 0.95:
                    multiplier_indicator = f" (×{scores['signal_multiplier']:.1f})"

                cluster_indicator = ""
                if scores['cluster_bonus'] > 0:
                    cluster_indicator = f" +{scores['cluster_bonus']:.0f} cluster"

                print(f"  {wallet['address'][:10]}... - Score: {scores['total_score']:.1f}{multiplier_indicator}{cluster_indicator}")
                scored_count += 1

        print(f"✅ Scored {scored_count} wallets")
        return scored_count

    async def get_leaderboard(self, limit: int = 50, min_score: float = 30.0) -> List[Dict[str, Any]]:
        """Get ranked leaderboard of wallets by insider score"""
        wallets = await self.db.get_top_wallets(limit=limit * 2)

        # Filter by minimum score
        qualified = [w for w in wallets if w['insider_score'] >= min_score]

        # Add score category
        for wallet in qualified:
            wallet['score_category'] = self.get_score_category(wallet['insider_score'])

        return qualified[:limit]

    def get_score_category(self, score: float) -> str:
        """
        Get category label for a score

        Note: With multipliers, scores can exceed 100!
        """
        if score >= 100:
            return "whale"  # New category for super-insiders
        elif score >= 70:
            return "insider"
        elif score >= 50:
            return "edge"
        elif score >= 30:
            return "skilled"
        else:
            return "normal"

    async def get_detailed_score_breakdown(self, wallet_address: str) -> Dict[str, Any]:
        """Get detailed scoring breakdown for a wallet"""
        wallet = await self.db.get_wallet(wallet_address)
        if not wallet:
            return None

        scores = await self.calculate_insider_score(wallet_address)

        # Get cluster info if applicable
        cluster_info = None
        if wallet.get('cluster_id'):
            cluster = await self.db.get_cluster(wallet['cluster_id'])
            if cluster:
                cluster_wallets = await self.db.get_wallets_by_cluster(wallet['cluster_id'])
                cluster_info = {
                    'cluster_id': wallet['cluster_id'],
                    'wallet_count': cluster['wallet_count'],
                    'combined_win_rate': cluster['combined_win_rate'],
                    'member_addresses': [w['address'] for w in cluster_wallets]
                }

        return {
            'wallet': wallet,
            'scores': scores,
            'category': self.get_score_category(scores['total_score']),
            'interpretation': self._get_score_interpretation(scores),
            'cluster_info': cluster_info
        }

    def _get_score_interpretation(self, scores: Dict[str, float]) -> str:
        """Generate human-readable interpretation of scores"""
        parts = []

        if scores['win_rate_score'] >= 30:
            parts.append("Exceptional win rate")
        elif scores['win_rate_score'] >= 20:
            parts.append("Strong win rate")

        if scores['profit_factor_score'] >= 20:
            parts.append("highly profitable")

        if scores['signal_multiplier'] > 1.2:
            parts.append("strong behavioral signals")
        elif scores['signal_multiplier'] < 0.9:
            parts.append("weak signals")

        if scores['cluster_bonus'] > 0:
            parts.append(f"part of suspicious cluster (+{scores['cluster_bonus']:.0f} pts)")

        if not parts:
            return "Normal trading patterns"

        return "; ".join(parts).capitalize()
