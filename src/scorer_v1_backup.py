"""Insider scoring algorithm for Polymarket wallets"""
import statistics
from typing import Dict, Any, List
from datetime import datetime, timedelta
import config
from src.database import Database


class InsiderScorer:
    """Scores wallets based on trading patterns to identify potential insiders"""

    def __init__(self):
        self.db = Database()

    def calculate_win_rate_score(self, win_rate: float) -> float:
        """
        Calculate score based on win rate (0-40 points)

        50% win rate = 0 points (coin flip)
        70%+ win rate = 40 points (maximum)

        Formula: (win_rate - 0.5) * 200
        """
        if win_rate <= 0.5:
            return 0.0

        score = (win_rate - 0.5) * 200
        return min(40.0, score)

    def calculate_profit_factor_score(self, profit_factor: float) -> float:
        """
        Calculate score based on profit factor (0-30 points)

        Profit factor = total_profit / total_loss
        - 1.0 = break even (0 points)
        - 3.0+ = excellent (30 points)

        Formula: min(30, profit_factor * 10)
        """
        if profit_factor <= 1.0:
            return 0.0

        score = (profit_factor - 1.0) * 15
        return min(30.0, score)

    def calculate_consistency_score(self, position_sizes: List[float]) -> float:
        """
        Calculate score based on bet size consistency (0-15 points)

        Insiders often bet similar amounts across markets.
        Low coefficient of variation = high consistency = high score

        CoV = std_dev / mean
        - 0.0-0.2 = very consistent (15 points)
        - 0.5+ = inconsistent (0 points)
        """
        if not position_sizes or len(position_sizes) < 3:
            return 0.0

        mean_size = statistics.mean(position_sizes)
        if mean_size == 0:
            return 0.0

        std_dev = statistics.stdev(position_sizes)
        coefficient_of_variation = std_dev / mean_size

        # Lower CoV = more consistent = higher score
        if coefficient_of_variation <= 0.2:
            score = 15.0
        elif coefficient_of_variation >= 0.5:
            score = 0.0
        else:
            # Linear interpolation between 0.2 and 0.5
            score = 15.0 * (0.5 - coefficient_of_variation) / 0.3

        return max(0.0, min(15.0, score))

    async def calculate_timing_score(self, wallet_address: str) -> float:
        """
        Calculate score based on timing of trades (0-15 points)

        Suspicious if wallet consistently bets close to resolution.
        Measures average time between trade and market resolution.

        - 1 hour avg = very suspicious (15 points)
        - 24 hours avg = somewhat suspicious (7.5 points)
        - 7+ days avg = normal (0 points)
        """
        trades = await self.db.get_trades_by_wallet(wallet_address)

        if not trades:
            return 0.0

        # Get trades with resolved markets
        timing_diffs = []

        for trade in trades:
            market = await self.db.get_market(trade['market_id'])

            if market and market['resolved_at']:
                # Calculate time between trade and resolution
                trade_time = trade['timestamp']
                if isinstance(trade_time, str):
                    trade_time = datetime.fromisoformat(trade_time)

                resolved_time = market['resolved_at']
                if isinstance(resolved_time, str):
                    resolved_time = datetime.fromisoformat(resolved_time)

                time_diff = (resolved_time - trade_time).total_seconds() / 3600  # hours

                # Only count positive differences (trades before resolution)
                if time_diff > 0:
                    timing_diffs.append(time_diff)

        if not timing_diffs:
            return 0.0

        avg_hours_before_resolution = statistics.mean(timing_diffs)

        # Score based on average timing
        if avg_hours_before_resolution <= 1:
            score = 15.0
        elif avg_hours_before_resolution >= 168:  # 7 days
            score = 0.0
        else:
            # Logarithmic scale (closer to resolution = higher score)
            # 1 hour = 15 pts, 24 hours = 7.5 pts, 168 hours = 0 pts
            import math
            score = 15.0 * (1 - (math.log(avg_hours_before_resolution) / math.log(168)))

        return max(0.0, min(15.0, score))

    async def calculate_insider_score(self, wallet_address: str) -> Dict[str, float]:
        """
        Calculate comprehensive insider score for a wallet

        Returns:
            Dict with:
            - total_score: Overall score (0-100)
            - win_rate_score: Win rate component (0-40)
            - profit_factor_score: Profit factor component (0-30)
            - consistency_score: Bet consistency component (0-15)
            - timing_score: Timing component (0-15)
        """
        # Get wallet data
        wallet = await self.db.get_wallet(wallet_address)

        if not wallet:
            return {
                'total_score': 0.0,
                'win_rate_score': 0.0,
                'profit_factor_score': 0.0,
                'consistency_score': 0.0,
                'timing_score': 0.0
            }

        # Minimum activity threshold
        if wallet['total_trades'] < config.MIN_TRADES_FOR_SCORING:
            return {
                'total_score': 0.0,
                'win_rate_score': 0.0,
                'profit_factor_score': 0.0,
                'consistency_score': 0.0,
                'timing_score': 0.0
            }

        # Calculate win rate score
        win_rate_score = self.calculate_win_rate_score(wallet['win_rate'])

        # Calculate profit factor
        total_profit = max(0, wallet['profit_usd'])
        total_loss = abs(min(0, wallet['profit_usd']))

        if total_loss > 0:
            profit_factor = total_profit / total_loss
        else:
            profit_factor = total_profit if total_profit > 0 else 1.0

        profit_factor_score = self.calculate_profit_factor_score(profit_factor)

        # Calculate consistency score
        # Get position sizes from trades
        trades = await self.db.get_trades_by_wallet(wallet_address)
        from collections import defaultdict
        positions_by_market = defaultdict(float)

        for trade in trades:
            positions_by_market[trade['market_id']] += trade['cost_usd']

        position_sizes = list(positions_by_market.values())
        consistency_score = self.calculate_consistency_score(position_sizes)

        # Calculate timing score
        timing_score = await self.calculate_timing_score(wallet_address)

        # Total score
        total_score = (
            win_rate_score +
            profit_factor_score +
            consistency_score +
            timing_score
        )

        return {
            'total_score': round(total_score, 2),
            'win_rate_score': round(win_rate_score, 2),
            'profit_factor_score': round(profit_factor_score, 2),
            'consistency_score': round(consistency_score, 2),
            'timing_score': round(timing_score, 2)
        }

    async def score_wallet_and_update(self, wallet_address: str) -> float:
        """
        Calculate insider score and update wallet in database

        Returns:
            Total insider score
        """
        scores = await self.calculate_insider_score(wallet_address)

        await self.db.update_wallet_metrics(
            address=wallet_address,
            insider_score=scores['total_score']
        )

        return scores['total_score']

    async def score_all_wallets(self, min_trades: int = None) -> int:
        """
        Score all wallets in the database

        Args:
            min_trades: Minimum trades required (defaults to config value)

        Returns:
            Number of wallets scored
        """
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
                print(f"  {wallet['address'][:10]}... - Score: {scores['total_score']:.1f}")
                scored_count += 1

        print(f"✅ Scored {scored_count} wallets")
        return scored_count

    async def get_leaderboard(self, limit: int = 50, min_score: float = 30.0) -> List[Dict[str, Any]]:
        """
        Get ranked leaderboard of wallets by insider score

        Args:
            limit: Number of top wallets to return
            min_score: Minimum score to be included

        Returns:
            List of wallets with scores and metrics
        """
        wallets = await self.db.get_top_wallets(limit=limit * 2)  # Get extra to filter

        # Filter by minimum score
        qualified = [w for w in wallets if w['insider_score'] >= min_score]

        # Add score interpretation
        for wallet in qualified:
            wallet['score_category'] = self.get_score_category(wallet['insider_score'])

        return qualified[:limit]

    def get_score_category(self, score: float) -> str:
        """
        Get category label for a score

        Returns:
            "normal", "skilled", "edge", or "insider"
        """
        for category, (min_score, max_score) in config.INSIDER_SCORE_THRESHOLDS.items():
            if min_score <= score < max_score:
                return category

        return "normal"

    async def get_detailed_score_breakdown(self, wallet_address: str) -> Dict[str, Any]:
        """
        Get detailed scoring breakdown for a wallet

        Returns:
            Dict with wallet info, scores, and interpretation
        """
        wallet = await self.db.get_wallet(wallet_address)
        if not wallet:
            return None

        scores = await self.calculate_insider_score(wallet_address)

        return {
            'wallet': wallet,
            'scores': scores,
            'category': self.get_score_category(scores['total_score']),
            'interpretation': self._get_score_interpretation(scores)
        }

    def _get_score_interpretation(self, scores: Dict[str, float]) -> str:
        """Generate human-readable interpretation of scores"""
        parts = []

        if scores['win_rate_score'] >= 30:
            parts.append("Exceptional win rate")
        elif scores['win_rate_score'] >= 20:
            parts.append("Strong win rate")
        elif scores['win_rate_score'] >= 10:
            parts.append("Above-average win rate")

        if scores['profit_factor_score'] >= 20:
            parts.append("highly profitable")
        elif scores['profit_factor_score'] >= 10:
            parts.append("profitable")

        if scores['consistency_score'] >= 10:
            parts.append("consistent bet sizing")

        if scores['timing_score'] >= 10:
            parts.append("suspicious timing patterns")
        elif scores['timing_score'] >= 5:
            parts.append("notable timing advantage")

        if not parts:
            return "Normal trading patterns"

        return "; ".join(parts).capitalize()
