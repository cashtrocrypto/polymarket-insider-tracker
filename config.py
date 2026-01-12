"""Configuration management for Polymarket Tracker"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project paths
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
CONTRACTS_DIR = PROJECT_ROOT / "contracts"
ABIS_DIR = CONTRACTS_DIR / "abis"

# Ensure data directory exists
DATA_DIR.mkdir(exist_ok=True)

# Database
DB_PATH = os.getenv("DB_PATH", str(DATA_DIR / "tracker.db"))

# Polygon RPC
POLYGON_RPC_URL = os.getenv("POLYGON_RPC_URL")
if not POLYGON_RPC_URL:
    raise ValueError("POLYGON_RPC_URL must be set in .env file")

# Polymarket contract addresses (Polygon mainnet)
POLYMARKET_CTF_EXCHANGE = "0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E"
POLYMARKET_CONDITIONAL_TOKENS = "0x4D97DCd97eC945f40cF65F87097ACe5EA0476045"
USDC_POLYGON = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"

# Alert configuration
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Monitoring settings
POLLING_INTERVAL_SECONDS = int(os.getenv("POLLING_INTERVAL_SECONDS", "30"))
MIN_TRADE_THRESHOLD_USD = float(os.getenv("MIN_TRADE_THRESHOLD_USD", "100"))

# Scoring thresholds
MIN_TRADES_FOR_SCORING = 10
INSIDER_SCORE_THRESHOLDS = {
    "normal": (0, 30),
    "skilled": (30, 50),
    "edge": (50, 70),
    "insider": (70, 100),
}

# API settings
REQUEST_TIMEOUT = 30
MAX_RETRIES = 3
