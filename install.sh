#!/bin/bash

echo "🚀 Polymarket Insider Tracker - Installation Script"
echo "===================================================="
echo ""

# Check Python version
echo "Checking Python version..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.11+ first."
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "✅ Found Python $PYTHON_VERSION"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
echo "✅ Virtual environment created"
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "✅ Virtual environment activated"
echo ""

# Install dependencies
echo "Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo "✅ Dependencies installed"
echo ""

# Setup .env if it doesn't exist
if [ ! -f .env ]; then
    echo "Setting up .env file..."
    cp .env.example .env
    echo "✅ .env file created"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env and add your configuration:"
    echo "   - POLYGON_RPC_URL (required)"
    echo "   - DISCORD_WEBHOOK_URL or SLACK_WEBHOOK_URL (optional)"
    echo ""
else
    echo "✅ .env file already exists"
    echo ""
fi

# Create data directory
mkdir -p data
echo "✅ Data directory ready"
echo ""

echo "===================================================="
echo "✨ Installation complete!"
echo "===================================================="
echo ""
echo "Next steps:"
echo "1. Activate the virtual environment:"
echo "   source venv/bin/activate"
echo ""
echo "2. Edit .env with your RPC URL and webhook (if needed)"
echo ""
echo "3. Run the tracker:"
echo "   python3 run.py"
echo ""
echo "For help: python3 run.py --help"
echo ""
