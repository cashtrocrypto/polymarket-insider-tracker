"""Blockchain indexer for Polymarket trades on Polygon"""
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional
from web3 import Web3
from web3.exceptions import BlockNotFound
import config
from src.database import Database


class PolymarketIndexer:
    """Indexes Polymarket trades from Polygon blockchain"""

    def __init__(self):
        """Initialize web3 connection and contract"""
        self.w3 = Web3(Web3.HTTPProvider(config.POLYGON_RPC_URL))

        if not self.w3.is_connected():
            raise ConnectionError("Failed to connect to Polygon RPC")

        # Load CTF Exchange contract ABI
        abi_path = config.ABIS_DIR / "ctf_exchange.json"
        with open(abi_path, 'r') as f:
            abi = json.load(f)

        self.contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(config.POLYMARKET_CTF_EXCHANGE),
            abi=abi
        )

        self.db = Database()

        print(f"✅ Connected to Polygon (Chain ID: {self.w3.eth.chain_id})")
        print(f"📍 Monitoring contract: {config.POLYMARKET_CTF_EXCHANGE}")

    def get_current_block(self) -> int:
        """Get current block number"""
        return self.w3.eth.block_number

    def get_block_timestamp(self, block_number: int) -> datetime:
        """Get timestamp for a block"""
        try:
            block = self.w3.eth.get_block(block_number)
            return datetime.fromtimestamp(block['timestamp'])
        except BlockNotFound:
            return datetime.now()

    def estimate_block_from_timestamp(self, target_timestamp: datetime) -> int:
        """
        Estimate block number from timestamp
        Polygon blocks are ~2 seconds apart on average
        """
        current_block = self.get_current_block()
        current_time = self.get_block_timestamp(current_block)

        time_diff = (current_time - target_timestamp).total_seconds()
        blocks_diff = int(time_diff / 2)  # ~2 second block time on Polygon

        estimated_block = max(0, current_block - blocks_diff)
        return estimated_block

    async def fetch_order_filled_events(
        self,
        from_block: int,
        to_block: int = None,
        chunk_size: int = 2000
    ) -> List[Dict[str, Any]]:
        """
        Fetch OrderFilled events from CTF Exchange contract with pagination

        Args:
            from_block: Starting block number
            to_block: Ending block number (defaults to latest)
            chunk_size: Number of blocks to query at once (to avoid RPC limits)

        Returns:
            List of parsed trade events
        """
        if to_block is None:
            to_block = self.get_current_block()

        all_events = []
        current_from = from_block

        print(f"📥 Fetching events from block {from_block} to {to_block}...")

        while current_from <= to_block:
            current_to = min(current_from + chunk_size - 1, to_block)

            try:
                # Fetch OrderFilled events
                events = self.contract.events.OrderFilled().get_logs(
                    fromBlock=current_from,
                    toBlock=current_to
                )

                if events:
                    print(f"  Found {len(events)} events in blocks {current_from}-{current_to}")
                    all_events.extend(events)

                current_from = current_to + 1

                # Small delay to avoid rate limiting
                time.sleep(0.1)

            except Exception as e:
                print(f"⚠️  Error fetching blocks {current_from}-{current_to}: {e}")
                # Reduce chunk size and retry
                if chunk_size > 100:
                    chunk_size = chunk_size // 2
                    print(f"  Reducing chunk size to {chunk_size}")
                else:
                    # Skip this chunk
                    current_from = current_to + 1

        print(f"✅ Total events fetched: {len(all_events)}")
        return all_events

    def parse_order_filled_event(self, event: Any) -> Dict[str, Any]:
        """
        Parse OrderFilled event into trade data

        Event fields:
        - orderHash: unique order identifier
        - maker: address that created the order
        - taker: address that filled the order
        - makerAssetId: token ID maker is selling
        - takerAssetId: token ID taker is selling (usually USDC)
        - makerAmountFilled: amount of maker tokens filled
        - takerAmountFilled: amount of taker tokens filled (cost in USDC)
        - fee: fee charged
        """
        args = event['args']

        # Get transaction details
        tx_hash = event['transactionHash'].hex()
        block_number = event['blockNumber']
        timestamp = self.get_block_timestamp(block_number)

        # Parse trade data
        maker = args['maker']
        taker = args['taker']
        maker_asset_id = args['makerAssetId']
        taker_asset_id = args['takerAssetId']
        maker_amount = args['makerAmountFilled']
        taker_amount = args['takerAmountFilled']
        fee = args['fee']

        # Determine which side is the conditional token (market position)
        # Usually takerAssetId is the collateral (USDC) and makerAssetId is the outcome token
        # The market_id is embedded in the asset ID
        market_id = str(maker_asset_id)

        # Calculate price (taker pays / maker receives in shares)
        # Price is in USDC terms, need to convert from wei (6 decimals for USDC)
        shares = maker_amount / 1e18  # Conditional tokens use 18 decimals
        cost_usd = taker_amount / 1e6  # USDC uses 6 decimals
        price = cost_usd / shares if shares > 0 else 0

        # We'll track both maker and taker as separate trades
        return {
            'tx_hash': tx_hash,
            'block_number': block_number,
            'timestamp': timestamp,
            'maker': maker,
            'taker': taker,
            'market_id': market_id,
            'maker_asset_id': maker_asset_id,
            'taker_asset_id': taker_asset_id,
            'shares': shares,
            'price': price,
            'cost_usd': cost_usd,
            'fee': fee / 1e6  # Fee in USDC
        }

    async def index_trades(
        self,
        from_block: int = None,
        to_block: int = None,
        days_back: int = None
    ) -> int:
        """
        Index trades and store in database

        Args:
            from_block: Starting block (optional)
            to_block: Ending block (optional, defaults to latest)
            days_back: Number of days to look back (alternative to from_block)

        Returns:
            Number of trades indexed
        """
        # Determine starting block
        if from_block is None:
            if days_back:
                target_time = datetime.now() - timedelta(days=days_back)
                from_block = self.estimate_block_from_timestamp(target_time)
                print(f"📅 Indexing last {days_back} days (from block ~{from_block})")
            else:
                # Default to last 7 days
                target_time = datetime.now() - timedelta(days=7)
                from_block = self.estimate_block_from_timestamp(target_time)
                print(f"📅 Indexing last 7 days (from block ~{from_block})")

        # Fetch events
        events = await self.fetch_order_filled_events(from_block, to_block)

        if not events:
            print("ℹ️  No events found")
            return 0

        # Parse and store trades
        print(f"💾 Storing trades in database...")
        trades_added = 0

        for event in events:
            try:
                trade_data = self.parse_order_filled_event(event)

                # Store maker's trade (selling outcome tokens for USDC)
                await self.db.insert_wallet(trade_data['maker'], trade_data['timestamp'])
                await self.db.insert_trade(
                    tx_hash=f"{trade_data['tx_hash']}_maker",
                    wallet_address=trade_data['maker'],
                    market_id=trade_data['market_id'],
                    direction="SELL",  # Maker is selling outcome tokens
                    shares=trade_data['shares'],
                    price=trade_data['price'],
                    cost_usd=trade_data['cost_usd'],
                    timestamp=trade_data['timestamp']
                )

                # Store taker's trade (buying outcome tokens with USDC)
                await self.db.insert_wallet(trade_data['taker'], trade_data['timestamp'])
                await self.db.insert_trade(
                    tx_hash=f"{trade_data['tx_hash']}_taker",
                    wallet_address=trade_data['taker'],
                    market_id=trade_data['market_id'],
                    direction="BUY",  # Taker is buying outcome tokens
                    shares=trade_data['shares'],
                    price=trade_data['price'],
                    cost_usd=trade_data['cost_usd'],
                    timestamp=trade_data['timestamp']
                )

                trades_added += 2  # Both maker and taker

            except Exception as e:
                print(f"⚠️  Error processing event: {e}")
                continue

        print(f"✅ Indexed {trades_added} trades from {len(events)} events")
        return trades_added

    async def get_latest_indexed_block(self) -> Optional[int]:
        """Get the latest block number we've indexed"""
        # Query most recent trade and get its block
        # For now, we'll just return None and rely on manual specification
        # In production, we'd store this in the database
        return None

    async def sync_new_trades(self) -> int:
        """
        Sync new trades since last index
        Useful for ongoing monitoring
        """
        latest_indexed = await self.get_latest_indexed_block()

        if latest_indexed:
            from_block = latest_indexed + 1
        else:
            # Default to last hour if no previous index
            target_time = datetime.now() - timedelta(hours=1)
            from_block = self.estimate_block_from_timestamp(target_time)

        return await self.index_trades(from_block=from_block)
