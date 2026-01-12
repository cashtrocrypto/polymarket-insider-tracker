"""Market metadata fetcher and categorizer for Polymarket"""
import re
from typing import Dict, Any, Optional
from datetime import datetime
from src.database import Database


class MarketCategorizer:
    """Categorizes Polymarket markets and fetches metadata"""

    # Category keywords for classification
    CATEGORY_KEYWORDS = {
        'politics': [
            'election', 'president', 'senate', 'congress', 'governor', 'vote', 'polling',
            'democrat', 'republican', 'trump', 'biden', 'politics', 'white house',
            'cabinet', 'impeach', 'legislation', 'bill', 'law', 'supreme court'
        ],
        'sports': [
            'nfl', 'nba', 'mlb', 'nhl', 'fifa', 'world cup', 'super bowl', 'championship',
            'playoffs', 'game', 'team', 'player', 'coach', 'mvp', 'finals', 'match',
            'tournament', 'league', 'soccer', 'football', 'basketball', 'baseball', 'hockey'
        ],
        'crypto': [
            'bitcoin', 'ethereum', 'btc', 'eth', 'crypto', 'blockchain', 'defi', 'nft',
            'coin', 'token', 'exchange', 'wallet', 'mining', 'staking', 'dao', 'web3',
            'solana', 'cardano', 'dogecoin', 'altcoin', 'satoshi'
        ],
        'entertainment': [
            'movie', 'film', 'oscar', 'emmy', 'grammy', 'music', 'album', 'song', 'artist',
            'actor', 'actress', 'director', 'tv show', 'series', 'netflix', 'streaming',
            'box office', 'celebrity', 'awards', 'concert', 'tour'
        ],
        'science': [
            'covid', 'vaccine', 'pandemic', 'virus', 'disease', 'cure', 'treatment',
            'fda', 'nasa', 'space', 'mars', 'moon', 'rocket', 'climate', 'temperature',
            'earthquake', 'hurricane', 'weather', 'research', 'study', 'discovery'
        ]
    }

    def __init__(self):
        self.db = Database()

    def categorize_market(self, question: str) -> str:
        """
        Categorize a market based on its question text

        Returns:
            Category string: 'politics', 'sports', 'crypto', 'entertainment', 'science', or 'other'
        """
        question_lower = question.lower()

        # Count keyword matches for each category
        category_scores = {}
        for category, keywords in self.CATEGORY_KEYWORDS.items():
            score = sum(1 for keyword in keywords if keyword in question_lower)
            if score > 0:
                category_scores[category] = score

        if not category_scores:
            return 'other'

        # Return category with highest score
        return max(category_scores, key=category_scores.get)

    async def update_market_category(self, market_id: str, question: str) -> str:
        """
        Categorize and update a market in the database

        Returns:
            The assigned category
        """
        category = self.categorize_market(question)

        # Update market with category
        market = await self.db.get_market(market_id)
        if market:
            await self.db.insert_market(
                market_id=market_id,
                question=question,
                category=category,
                outcome=market.get('outcome'),
                resolved_at=market.get('resolved_at'),
                polymarket_url=market.get('polymarket_url'),
                total_volume=market.get('total_volume')
            )
        else:
            # New market
            await self.db.insert_market(
                market_id=market_id,
                question=question,
                category=category
            )

        return category

    async def categorize_all_markets(self) -> Dict[str, int]:
        """
        Categorize all markets in the database

        Returns:
            Dict with count per category
        """
        # This would require a method to get all markets
        # For now, we'll update as we encounter them
        print("📊 Categorizing markets...")

        category_counts = {
            'politics': 0,
            'sports': 0,
            'crypto': 0,
            'entertainment': 0,
            'science': 0,
            'other': 0
        }

        # Note: In practice, this would iterate through all markets
        # and call update_market_category for each

        return category_counts

    def calculate_daily_volume(self, market_id: str, date: datetime) -> float:
        """
        Calculate trading volume for a market on a specific day

        This would query trades from that market on that day and sum the volumes.
        For now, returning estimate based on available data.
        """
        # TODO: Implement actual daily volume calculation
        # Would need to query trades table filtered by market_id and date
        return 0.0

    async def update_market_final_prices(
        self,
        market_id: str,
        final_yes_price: float,
        final_no_price: float
    ) -> None:
        """
        Update final prices before market resolution

        These prices are used for contrarian detection
        """
        market = await self.db.get_market(market_id)
        if market:
            await self.db.insert_market(
                market_id=market_id,
                question=market['question'],
                category=market.get('category', 'other'),
                outcome=market.get('outcome'),
                resolved_at=market.get('resolved_at'),
                polymarket_url=market.get('polymarket_url'),
                total_volume=market.get('total_volume'),
                final_yes_price=final_yes_price,
                final_no_price=final_no_price
            )

    def is_contrarian_bet(self, bet_price: float, bet_direction: str) -> bool:
        """
        Determine if a bet was contrarian (betting against market consensus)

        Contrarian = betting on the side with <35% implied probability

        Args:
            bet_price: Price paid for the position (0.0-1.0)
            bet_direction: 'BUY' or 'SELL'

        Returns:
            True if contrarian, False otherwise
        """
        # If buying YES shares at < 0.35, that's contrarian (market thinks NO)
        # If buying NO shares (selling YES) when YES price > 0.65, that's contrarian

        if bet_direction == 'BUY':
            # Buying YES shares at low price = contrarian
            return bet_price < 0.35
        else:  # SELL
            # Selling YES (buying NO) when YES price is high = contrarian
            return bet_price > 0.65

    async def calculate_market_total_volume(self, market_id: str) -> float:
        """
        Calculate total trading volume for a market

        Returns:
            Total volume in USD
        """
        trades = await self.db.get_trades_by_market(market_id)
        total_volume = sum(trade['cost_usd'] for trade in trades)
        return total_volume

    async def update_all_market_volumes(self) -> int:
        """
        Update total_volume for all markets

        Returns:
            Number of markets updated
        """
        # Would need to get all unique market_ids from trades
        # For each, calculate total volume and update market record
        print("📊 Updating market volumes...")
        return 0

    def get_category_distribution(self, markets: list) -> Dict[str, float]:
        """
        Get percentage distribution of markets across categories

        Args:
            markets: List of market dicts with 'category' field

        Returns:
            Dict mapping category to percentage (0.0-1.0)
        """
        if not markets:
            return {}

        category_counts = {}
        for market in markets:
            category = market.get('category', 'other')
            category_counts[category] = category_counts.get(category, 0) + 1

        total = len(markets)
        return {cat: count / total for cat, count in category_counts.items()}


# Utility functions

def extract_market_id_from_url(url: str) -> Optional[str]:
    """Extract market ID from Polymarket URL"""
    # URL format: https://polymarket.com/event/[slug]?tid=[market_id]
    match = re.search(r'tid=([a-zA-Z0-9-]+)', url)
    if match:
        return match.group(1)
    return None


def build_polymarket_url(market_id: str, slug: str = None) -> str:
    """Build Polymarket URL from market ID"""
    if slug:
        return f"https://polymarket.com/event/{slug}?tid={market_id}"
    else:
        return f"https://polymarket.com/market/{market_id}"
