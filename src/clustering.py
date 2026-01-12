"""Wallet clustering and sybil detection for Polymarket"""
import hashlib
from typing import List, Dict, Any, Set, Optional
from collections import defaultdict
from datetime import datetime, timedelta
from src.database import Database


class WalletClusterer:
    """Identifies wallet clusters for sybil detection"""

    def __init__(self):
        self.db = Database()

    async def cluster_all_wallets(self, min_similarity: float = 0.85) -> List[Dict[str, Any]]:
        """
        Cluster all wallets based on funding sources and betting patterns

        Args:
            min_similarity: Minimum similarity score to group wallets (0.0-1.0)

        Returns:
            List of cluster dicts
        """
        print("🔍 Clustering wallets for sybil detection...")

        wallets = await self.db.get_all_wallets()

        if len(wallets) < 2:
            print("  Not enough wallets to cluster")
            return []

        # Build clusters
        clusters = []
        unclustered_wallets = set(w['address'] for w in wallets)

        for wallet in wallets:
            if wallet['address'] not in unclustered_wallets:
                continue  # Already clustered

            # Start new cluster
            cluster_wallets = [wallet['address']]
            unclustered_wallets.remove(wallet['address'])

            # Find similar wallets
            for other_wallet in wallets:
                if other_wallet['address'] not in unclustered_wallets:
                    continue

                # Check funding source similarity
                if await self.shares_funding_source(wallet['address'], other_wallet['address']):
                    cluster_wallets.append(other_wallet['address'])
                    unclustered_wallets.remove(other_wallet['address'])
                    continue

                # Check betting pattern similarity
                similarity = await self.betting_pattern_similarity(
                    wallet['address'],
                    other_wallet['address']
                )

                if similarity >= min_similarity:
                    cluster_wallets.append(other_wallet['address'])
                    unclustered_wallets.remove(other_wallet['address'])

            # Only create cluster if multiple wallets
            if len(cluster_wallets) > 1:
                cluster_id = self._generate_cluster_id(cluster_wallets)
                cluster_data = await self._create_cluster(cluster_id, cluster_wallets)
                clusters.append(cluster_data)

        print(f"  ✅ Found {len(clusters)} wallet clusters")
        return clusters

    async def shares_funding_source(self, wallet1: str, wallet2: str) -> bool:
        """
        Check if two wallets share a common funding source

        Returns:
            True if they have a common funding source
        """
        # Get funding sources for both wallets
        sources1 = await self.db.get_funding_sources(wallet1)
        sources2 = await self.db.get_funding_sources(wallet2)

        if not sources1 or not sources2:
            return False

        # Extract from_address from each
        addrs1 = set(s['from_address'] for s in sources1)
        addrs2 = set(s['from_address'] for s in sources2)

        # Check for overlap
        common = addrs1 & addrs2
        return len(common) > 0

    async def betting_pattern_similarity(self, wallet1: str, wallet2: str) -> float:
        """
        Calculate behavioral similarity between two wallets

        Considers:
        - Bet on same markets
        - Similar timing
        - Similar position sizes
        - Same direction bias

        Returns:
            Similarity score (0.0-1.0)
        """
        trades1 = await self.db.get_trades_by_wallet(wallet1)
        trades2 = await self.db.get_trades_by_wallet(wallet2)

        if not trades1 or not trades2:
            return 0.0

        # Market overlap
        markets1 = set(t['market_id'] for t in trades1)
        markets2 = set(t['market_id'] for t in trades2)
        market_overlap = len(markets1 & markets2) / len(markets1 | markets2) if markets1 | markets2 else 0

        # Timing correlation (do they trade around the same time?)
        timing_similarity = self._calculate_timing_correlation(trades1, trades2)

        # Position size similarity
        sizes1 = [t['cost_usd'] for t in trades1]
        sizes2 = [t['cost_usd'] for t in trades2]
        size_similarity = self._calculate_size_similarity(sizes1, sizes2)

        # Weighted average
        similarity = (
            market_overlap * 0.5 +      # 50% weight on market overlap
            timing_similarity * 0.3 +    # 30% weight on timing
            size_similarity * 0.2        # 20% weight on size
        )

        return similarity

    def _calculate_timing_correlation(self, trades1: List[Dict], trades2: List[Dict]) -> float:
        """
        Calculate how often two wallets trade within similar timeframes

        Returns:
            Correlation score (0.0-1.0)
        """
        if not trades1 or not trades2:
            return 0.0

        # Count trades within 1 hour of each other
        time_window = timedelta(hours=1)
        correlated_trades = 0

        for t1 in trades1:
            t1_time = datetime.fromisoformat(t1['timestamp']) if isinstance(t1['timestamp'], str) else t1['timestamp']

            for t2 in trades2:
                t2_time = datetime.fromisoformat(t2['timestamp']) if isinstance(t2['timestamp'], str) else t2['timestamp']

                if abs((t1_time - t2_time).total_seconds()) < time_window.total_seconds():
                    correlated_trades += 1
                    break

        # Normalize by smaller wallet size
        min_trades = min(len(trades1), len(trades2))
        return correlated_trades / min_trades if min_trades > 0 else 0.0

    def _calculate_size_similarity(self, sizes1: List[float], sizes2: List[float]) -> float:
        """
        Calculate similarity in bet sizes

        Returns:
            Similarity score (0.0-1.0)
        """
        if not sizes1 or not sizes2:
            return 0.0

        avg1 = sum(sizes1) / len(sizes1)
        avg2 = sum(sizes2) / len(sizes2)

        # Coefficient of variation
        import statistics
        try:
            cv1 = statistics.stdev(sizes1) / avg1 if avg1 > 0 else 1.0
            cv2 = statistics.stdev(sizes2) / avg2 if avg2 > 0 else 1.0
        except:
            return 0.0

        # Similar CVs = similar betting patterns
        cv_diff = abs(cv1 - cv2)
        similarity = max(0, 1.0 - cv_diff)

        return similarity

    def _generate_cluster_id(self, wallet_addresses: List[str]) -> str:
        """Generate deterministic cluster ID from wallet addresses"""
        sorted_addresses = sorted(wallet_addresses)
        combined = ''.join(sorted_addresses)
        return hashlib.sha256(combined.encode()).hexdigest()[:16]

    async def _create_cluster(
        self,
        cluster_id: str,
        wallet_addresses: List[str]
    ) -> Dict[str, Any]:
        """
        Create and store a wallet cluster

        Returns:
            Cluster data dict
        """
        # Assign cluster_id to all wallets
        for address in wallet_addresses:
            await self.db.update_wallet_metrics(
                address=address,
                cluster_id=cluster_id
            )

        # Calculate combined statistics
        combined_stats = await self._calculate_cluster_stats(wallet_addresses)

        # Determine common funding source
        common_source = await self._find_common_funding_source(wallet_addresses)

        # Store cluster
        await self.db.insert_cluster(
            cluster_id=cluster_id,
            wallet_count=len(wallet_addresses),
            combined_trades=combined_stats['total_trades'],
            combined_wins=combined_stats['total_wins'],
            combined_win_rate=combined_stats['win_rate'],
            combined_volume_usd=combined_stats['total_volume'],
            common_funding_source=common_source
        )

        return {
            'cluster_id': cluster_id,
            'wallet_count': len(wallet_addresses),
            'wallets': wallet_addresses,
            'stats': combined_stats,
            'common_funding_source': common_source
        }

    async def _calculate_cluster_stats(self, wallet_addresses: List[str]) -> Dict[str, Any]:
        """Calculate combined statistics for a cluster"""
        total_trades = 0
        total_wins = 0
        total_losses = 0
        total_volume = 0.0

        for address in wallet_addresses:
            wallet = await self.db.get_wallet(address)
            if wallet:
                total_trades += wallet.get('total_trades', 0)
                total_wins += wallet.get('wins', 0)
                total_losses += wallet.get('losses', 0)
                total_volume += wallet.get('total_volume_usd', 0.0)

        resolved = total_wins + total_losses
        win_rate = total_wins / resolved if resolved > 0 else 0.0

        return {
            'total_trades': total_trades,
            'total_wins': total_wins,
            'total_losses': total_losses,
            'win_rate': win_rate,
            'total_volume': total_volume
        }

    async def _find_common_funding_source(self, wallet_addresses: List[str]) -> Optional[str]:
        """Find common funding source across wallets in cluster"""
        # Get funding sources for all wallets
        all_sources = []
        for address in wallet_addresses:
            sources = await self.db.get_funding_sources(address)
            all_sources.append(set(s['from_address'] for s in sources))

        if not all_sources:
            return None

        # Find intersection
        common = all_sources[0]
        for source_set in all_sources[1:]:
            common &= source_set

        if common:
            return list(common)[0]  # Return first common source

        return None

    async def get_cluster_info(self, cluster_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a cluster"""
        cluster = await self.db.get_cluster(cluster_id)
        if not cluster:
            return None

        wallets = await self.db.get_wallets_by_cluster(cluster_id)

        return {
            'cluster': cluster,
            'wallets': wallets,
            'wallet_count': len(wallets)
        }

    async def calculate_cluster_bonus(self, wallet_address: str) -> float:
        """
        Calculate score bonus for being part of a cluster

        Per PRD:
        - If wallet is part of a cluster with 3+ wallets, add +10 to score
        - If cluster has combined win rate >65%, add +15 to score

        Returns:
            Score bonus (0-25 points)
        """
        wallet = await self.db.get_wallet(wallet_address)
        if not wallet or not wallet.get('cluster_id'):
            return 0.0

        cluster = await self.db.get_cluster(wallet['cluster_id'])
        if not cluster:
            return 0.0

        bonus = 0.0

        # Cluster size bonus
        if cluster['wallet_count'] >= 3:
            bonus += 10.0

        # Cluster win rate bonus
        if cluster['combined_win_rate'] > 0.65:
            bonus += 15.0

        return bonus

    async def trace_funding_source(self, wallet_address: str, depth: int = 3) -> List[str]:
        """
        Recursively trace funding source back to origin

        Args:
            wallet_address: Wallet to trace
            depth: How many hops to follow

        Returns:
            List of addresses in funding chain
        """
        if depth == 0:
            return [wallet_address]

        funding_flows = await self.db.get_funding_sources(wallet_address)

        if not funding_flows:
            return [wallet_address]

        # Get most recent funding source
        latest = sorted(funding_flows, key=lambda x: x['timestamp'], reverse=True)[0]
        from_addr = latest['from_address']

        # Recursively trace
        chain = await self.trace_funding_source(from_addr, depth - 1)
        chain.append(wallet_address)

        return chain

    def classify_source_type(self, address: str) -> str:
        """
        Classify funding source type

        Returns:
            'cex', 'bridge', 'eoa', or 'contract'
        """
        # Known CEX deposit addresses (would need to maintain list)
        CEX_ADDRESSES = {
            # Binance, Coinbase, etc. deposit addresses would go here
        }

        # Known bridge contracts
        BRIDGE_ADDRESSES = {
            # Polygon bridge, etc.
        }

        if address in CEX_ADDRESSES:
            return 'cex'
        elif address in BRIDGE_ADDRESSES:
            return 'bridge'
        # Could check if it's a contract vs EOA via web3
        else:
            return 'eoa'
