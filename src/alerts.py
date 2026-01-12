"""Alert system for Polymarket trade notifications"""
import asyncio
import time
from typing import Dict, Any, Optional
from datetime import datetime
import requests
import config


class AlertSystem:
    """Sends notifications via Discord webhooks and other channels"""

    def __init__(self):
        self.discord_webhook_url = config.DISCORD_WEBHOOK_URL
        self.telegram_bot_token = config.TELEGRAM_BOT_TOKEN
        self.telegram_chat_id = config.TELEGRAM_CHAT_ID
        self.slack_webhook_url = getattr(config, 'SLACK_WEBHOOK_URL', None)

        # Rate limiting
        self.last_alert_time = 0
        self.min_alert_interval = 5  # Minimum seconds between alerts

        # Alert counter
        self.alerts_sent = 0

    def _should_send_alert(self) -> bool:
        """Check if enough time has passed since last alert (rate limiting)"""
        current_time = time.time()
        if current_time - self.last_alert_time < self.min_alert_interval:
            return False
        return True

    def _update_alert_time(self) -> None:
        """Update last alert timestamp"""
        self.last_alert_time = time.time()
        self.alerts_sent += 1

    def format_discord_alert(self, alert_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format alert data into Discord webhook payload with rich embed

        Returns:
            Discord webhook payload dict
        """
        wallet_stats = alert_data.get('wallet_stats')
        wallet_address = alert_data['wallet_address']

        # Determine emoji based on insider score
        if wallet_stats and wallet_stats['insider_score'] >= 70:
            emoji = "🔥"
            score_label = "INSIDER"
            color = 0xFF0000  # Red
        elif wallet_stats and wallet_stats['insider_score'] >= 50:
            emoji = "⭐"
            score_label = "EDGE"
            color = 0xFFA500  # Orange
        elif wallet_stats and wallet_stats['insider_score'] >= 30:
            emoji = "💪"
            score_label = "SKILLED"
            color = 0xFFD700  # Gold
        else:
            emoji = "📊"
            score_label = "TRACKED"
            color = 0x0099FF  # Blue

        # Direction emoji
        direction_emoji = "🟢" if alert_data['direction'] == "BUY" else "🔴"

        # Build embed
        embed = {
            "title": f"{emoji} {score_label} WALLET TRADE ALERT",
            "color": color,
            "timestamp": alert_data['timestamp'].isoformat() if isinstance(alert_data['timestamp'], datetime) else alert_data['timestamp'],
            "fields": []
        }

        # Wallet info
        wallet_short = f"{wallet_address[:6]}...{wallet_address[-4:]}"
        embed["fields"].append({
            "name": "👛 Wallet",
            "value": f"`{wallet_short}`",
            "inline": True
        })

        if wallet_stats:
            embed["fields"].append({
                "name": "📊 Score",
                "value": f"**{wallet_stats['insider_score']:.1f}** / 100",
                "inline": True
            })

            embed["fields"].append({
                "name": "🎯 Win Rate",
                "value": f"{wallet_stats['win_rate']:.1%} ({wallet_stats['wins']}W/{wallet_stats['losses']}L)",
                "inline": True
            })

            embed["fields"].append({
                "name": "💰 Profit",
                "value": f"${wallet_stats['profit_usd']:,.2f}",
                "inline": True
            })

            embed["fields"].append({
                "name": "📈 Total Trades",
                "value": f"{wallet_stats['total_trades']}",
                "inline": True
            })

            embed["fields"].append({
                "name": "💵 Volume",
                "value": f"${wallet_stats['total_volume_usd']:,.2f}",
                "inline": True
            })

        # Trade details
        embed["fields"].append({
            "name": f"{direction_emoji} Trade",
            "value": f"**{alert_data['direction']}** {alert_data['shares']:,.2f} shares @ ${alert_data['price']:.3f}",
            "inline": False
        })

        embed["fields"].append({
            "name": "💵 Cost",
            "value": f"${alert_data['cost_usd']:,.2f}",
            "inline": True
        })

        # Market info
        market_question = alert_data.get('market_question', 'Unknown Market')
        if len(market_question) > 100:
            market_question = market_question[:97] + "..."

        embed["fields"].append({
            "name": "🎯 Market",
            "value": market_question,
            "inline": False
        })

        if alert_data.get('market_url'):
            embed["url"] = alert_data['market_url']
            embed["fields"].append({
                "name": "🔗 Links",
                "value": f"[View Market]({alert_data['market_url']}) | [View TX](https://polygonscan.com/tx/{alert_data['tx_hash']})",
                "inline": False
            })

        # Footer
        embed["footer"] = {
            "text": "Polymarket Insider Tracker"
        }

        return {
            "embeds": [embed]
        }

    def send_discord_alert(self, alert_data: Dict[str, Any]) -> bool:
        """
        Send alert to Discord via webhook

        Returns:
            True if sent successfully, False otherwise
        """
        if not self.discord_webhook_url:
            print("⚠️  Discord webhook URL not configured")
            return False

        if not self._should_send_alert():
            print("⏳ Rate limited, skipping alert")
            return False

        try:
            payload = self.format_discord_alert(alert_data)

            response = requests.post(
                self.discord_webhook_url,
                json=payload,
                timeout=config.REQUEST_TIMEOUT
            )

            if response.status_code == 204:
                self._update_alert_time()
                print(f"✅ Discord alert sent (#{self.alerts_sent})")
                return True
            else:
                print(f"⚠️  Discord webhook failed: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            print(f"❌ Error sending Discord alert: {e}")
            return False

    def format_telegram_message(self, alert_data: Dict[str, Any]) -> str:
        """
        Format alert data into Telegram message

        Returns:
            Formatted message string (Markdown)
        """
        wallet_stats = alert_data.get('wallet_stats')
        wallet_address = alert_data['wallet_address']

        # Determine emoji based on insider score
        if wallet_stats and wallet_stats['insider_score'] >= 70:
            emoji = "🔥"
            score_label = "INSIDER"
        elif wallet_stats and wallet_stats['insider_score'] >= 50:
            emoji = "⭐"
            score_label = "EDGE"
        elif wallet_stats and wallet_stats['insider_score'] >= 30:
            emoji = "💪"
            score_label = "SKILLED"
        else:
            emoji = "📊"
            score_label = "TRACKED"

        direction_emoji = "🟢" if alert_data['direction'] == "BUY" else "🔴"

        # Build message
        lines = [
            f"{emoji} *{score_label} WALLET TRADE*",
            "",
            f"👛 Wallet: `{wallet_address[:10]}...{wallet_address[-4:]}`"
        ]

        if wallet_stats:
            lines.extend([
                f"📊 Score: *{wallet_stats['insider_score']:.1f}/100*",
                f"🎯 Win Rate: {wallet_stats['win_rate']:.1%} ({wallet_stats['wins']}W/{wallet_stats['losses']}L)",
                f"💰 Profit: ${wallet_stats['profit_usd']:,.2f}",
                f"📈 Trades: {wallet_stats['total_trades']}",
                ""
            ])

        lines.extend([
            f"{direction_emoji} *Trade:* {alert_data['direction']} {alert_data['shares']:,.2f} shares @ ${alert_data['price']:.3f}",
            f"💵 Cost: ${alert_data['cost_usd']:,.2f}",
            "",
            f"🎯 *Market:* {alert_data.get('market_question', 'Unknown')}",
        ])

        if alert_data.get('market_url'):
            lines.append(f"[View Market]({alert_data['market_url']})")

        return "\n".join(lines)

    def send_telegram_alert(self, alert_data: Dict[str, Any]) -> bool:
        """
        Send alert to Telegram via bot API

        Returns:
            True if sent successfully, False otherwise
        """
        if not self.telegram_bot_token or not self.telegram_chat_id:
            print("⚠️  Telegram not configured")
            return False

        if not self._should_send_alert():
            print("⏳ Rate limited, skipping alert")
            return False

        try:
            message = self.format_telegram_message(alert_data)

            url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
            payload = {
                "chat_id": self.telegram_chat_id,
                "text": message,
                "parse_mode": "Markdown",
                "disable_web_page_preview": False
            }

            response = requests.post(url, json=payload, timeout=config.REQUEST_TIMEOUT)

            if response.status_code == 200:
                self._update_alert_time()
                print(f"✅ Telegram alert sent (#{self.alerts_sent})")
                return True
            else:
                print(f"⚠️  Telegram API failed: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            print(f"❌ Error sending Telegram alert: {e}")
            return False

    def send_slack_alert(self, alert_data: Dict[str, Any]) -> bool:
        """
        Send alert to Slack via webhook

        Returns:
            True if sent successfully, False otherwise
        """
        if not self.slack_webhook_url:
            return False

        if not self._should_send_alert():
            print("⏳ Rate limited, skipping alert")
            return False

        try:
            wallet_stats = alert_data.get('wallet_stats')
            score = wallet_stats['insider_score'] if wallet_stats else 0

            # Determine emoji
            if score >= 70:
                emoji = ":fire:"
                color = "#FF0000"
            elif score >= 50:
                emoji = ":star:"
                color = "#FFA500"
            else:
                emoji = ":muscle:"
                color = "#FFD700"

            # Build Slack block message
            blocks = [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": f"{emoji} INSIDER ALERT - Score: {score:.1f}/100"
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Wallet:*\n`{alert_data['wallet_address'][:16]}...`"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Trade:*\n{alert_data['direction']} ${alert_data['cost_usd']:.2f}"
                        }
                    ]
                }
            ]

            if wallet_stats:
                blocks.append({
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Win Rate:*\n{wallet_stats['win_rate']:.1%}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Profit:*\n${wallet_stats['profit_usd']:,.0f}"
                        }
                    ]
                })

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Market:* {alert_data.get('market_question', 'Unknown')[:100]}"
                }
            })

            if alert_data.get('market_url'):
                blocks.append({
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "View Market"},
                            "url": alert_data['market_url']
                        }
                    ]
                })

            payload = {"blocks": blocks}

            response = requests.post(
                self.slack_webhook_url,
                json=payload,
                timeout=config.REQUEST_TIMEOUT
            )

            if response.status_code == 200:
                self._update_alert_time()
                print(f"✅ Slack alert sent (#{self.alerts_sent})")
                return True
            else:
                print(f"⚠️  Slack webhook failed: {response.status_code}")
                return False

        except Exception as e:
            print(f"❌ Error sending Slack alert: {e}")
            return False

    async def send_alert(self, alert_data: Dict[str, Any]) -> None:
        """
        Send alert through all configured channels

        Args:
            alert_data: Dict with trade and wallet information
        """
        # Send to Discord
        if self.discord_webhook_url:
            self.send_discord_alert(alert_data)

        # Send to Slack
        if self.slack_webhook_url:
            await asyncio.sleep(0.1)
            self.send_slack_alert(alert_data)

        # Send to Telegram
        if self.telegram_bot_token and self.telegram_chat_id:
            await asyncio.sleep(0.1)  # Small delay between different services
            self.send_telegram_alert(alert_data)

    def send_summary_alert(self, summary: Dict[str, Any]) -> None:
        """
        Send summary/digest alert (e.g., daily summary)

        Args:
            summary: Dict with summary statistics
        """
        if not self.discord_webhook_url:
            return

        embed = {
            "title": "📊 Daily Trading Summary",
            "color": 0x0099FF,
            "timestamp": datetime.now().isoformat(),
            "fields": [
                {
                    "name": "🔍 Tracked Wallets",
                    "value": f"{summary.get('tracked_wallets', 0)}",
                    "inline": True
                },
                {
                    "name": "💰 Total Trades",
                    "value": f"{summary.get('total_trades', 0)}",
                    "inline": True
                },
                {
                    "name": "💵 Total Volume",
                    "value": f"${summary.get('total_volume', 0):,.2f}",
                    "inline": True
                }
            ],
            "footer": {
                "text": "Polymarket Insider Tracker"
            }
        }

        try:
            requests.post(
                self.discord_webhook_url,
                json={"embeds": [embed]},
                timeout=config.REQUEST_TIMEOUT
            )
            print("✅ Summary alert sent")
        except Exception as e:
            print(f"❌ Error sending summary: {e}")

    def test_discord_connection(self) -> bool:
        """Test Discord webhook connection"""
        if not self.discord_webhook_url:
            print("❌ Discord webhook URL not configured")
            return False

        test_payload = {
            "embeds": [{
                "title": "✅ Test Alert",
                "description": "Polymarket Insider Tracker is connected!",
                "color": 0x00FF00,
                "timestamp": datetime.now().isoformat()
            }]
        }

        try:
            response = requests.post(
                self.discord_webhook_url,
                json=test_payload,
                timeout=config.REQUEST_TIMEOUT
            )

            if response.status_code == 204:
                print("✅ Discord webhook is working!")
                return True
            else:
                print(f"❌ Discord webhook failed: {response.status_code}")
                return False

        except Exception as e:
            print(f"❌ Error testing Discord: {e}")
            return False
