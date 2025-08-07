"""Slack integration for sending notifications."""

import logging
from typing import Any, Optional

import httpx
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from src.config import SlackEndpointConfig, config

logger = logging.getLogger(__name__)


class SlackClient:
    """Client for sending Slack notifications."""

    def __init__(self):
        self.default_webhook_url = config.slack_webhook_url
        self.default_bot_token = config.slack_bot_token
        self.default_web_client = (
            WebClient(token=self.default_bot_token) if self.default_bot_token else None
        )

    async def send_webhook_message(
        self,
        text: str,
        blocks: Optional[list[dict[str, Any]]] = None,
        attachments: Optional[list[dict[str, Any]]] = None,
        webhook_url: Optional[str] = None,
    ) -> bool:
        """
        Send a message via Slack incoming webhook.

        Args:
            text: The message text
            blocks: Optional Slack blocks for rich formatting
            attachments: Optional message attachments
            webhook_url: Override webhook URL

        Returns:
            bool: True if message was sent successfully
        """
        url = webhook_url or self.default_webhook_url
        if not url:
            logger.error("No Slack webhook URL configured")
            return False

        payload = {"text": text}
        if blocks:
            payload["blocks"] = blocks
        if attachments:
            payload["attachments"] = attachments

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                    timeout=30.0,
                )
                response.raise_for_status()
                logger.info("Successfully sent Slack webhook message")
                return True

        except Exception as e:
            logger.error(f"Failed to send Slack webhook message: {e}")
            return False

    def send_bot_message(
        self,
        channel: str,
        text: str,
        blocks: Optional[list[dict[str, Any]]] = None,
        bot_token: Optional[str] = None,
    ) -> bool:
        """
        Send a message via Slack Bot API.

        Args:
            channel: The channel to send to
            text: The message text
            blocks: Optional Slack blocks for rich formatting
            bot_token: Override bot token

        Returns:
            bool: True if message was sent successfully
        """
        token = bot_token or self.default_bot_token
        if not token:
            logger.error("No Slack bot token configured")
            return False

        try:
            web_client = WebClient(token=token)
            _ = web_client.chat_postMessage(
                channel=channel,
                text=text,
                blocks=blocks,
            )
            logger.info(f"Successfully sent Slack bot message to {channel}")
            return True

        except SlackApiError as e:
            logger.error(f"Failed to send Slack bot message: {e}")
            return False

    async def send_log_event_notification(
        self,
        event_type: str,
        project_name: str,
        details: dict[str, Any],
        endpoint_config: SlackEndpointConfig,
    ) -> bool:
        """
        Send a formatted notification for a specific log event type.

        Args:
            event_type: The type of log event (user-feedback, errors, etc.)
            project_name: The Braintrust project name
            details: Event details from the webhook
            endpoint_config: Configuration for this specific endpoint

        Returns:
            bool: True if message was sent successfully
        """
        automation_name = details.get("automation_name", f"{event_type.title()} Alert")
        emoji = endpoint_config.custom_emoji

        # Create priority-based text
        text = f"{emoji} {automation_name}"
        if endpoint_config.priority == "critical":
            text = f"🚨 CRITICAL: {text}"
        elif endpoint_config.priority == "high":
            text = f"⚠️ HIGH: {text}"

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{emoji} {automation_name}",
                },
            }
        ]

        # Add priority banner for high/critical alerts
        if endpoint_config.priority in ["high", "critical"]:
            priority_emoji = "🚨" if endpoint_config.priority == "critical" else "⚠️"
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{priority_emoji} *{endpoint_config.priority.upper()} PRIORITY ALERT*",
                    },
                }
            )

        # Add mentions if configured
        if endpoint_config.mention_users:
            mentions = " ".join(endpoint_config.mention_users)
            blocks.append(
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f"📢 {mentions}"},
                }
            )

        # Add the main message/summary
        if details.get("message"):
            blocks.append(
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": details["message"]},
                }
            )

        # Add count information prominently for errors/feedback
        if details.get("count") and event_type in ["user-feedback", "errors"]:
            count_text = f"*{details['count']} incidents* in the last period"
            if event_type == "user-feedback":
                count_text = f"*{details['count']} negative feedback* reports"
            elif event_type == "errors":
                count_text = f"*{details['count']} errors* detected"

            blocks.append(
                {"type": "section", "text": {"type": "mrkdwn", "text": count_text}}
            )

        # Add BTQL filter in a code block
        if details.get("btql_filter"):
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Filter:* `{details['btql_filter']}`",
                    },
                }
            )

        # Add action buttons if URLs are available
        actions = []
        if details.get("related_logs_url"):
            logger.info(
                f"Adding view logs button with URL: {details['related_logs_url']}"
            )
            actions.append(
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "View logs"},
                    "url": details["related_logs_url"],
                }
            )

        if details.get("automation_url"):
            logger.info(
                f"Adding configure rule button with URL: {details['automation_url']}"
            )
            actions.append(
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Configure rule"},
                    "url": details["automation_url"],
                }
            )

        if actions:
            logger.info(f"Adding actions: {actions}")
            blocks.append({"type": "actions", "elements": actions})

        # Add metadata section at the bottom
        metadata_fields = []

        if event_type:
            metadata_fields.append(f"Type {event_type.replace('-', ' ').title()}")

        if details.get("interval_minutes"):
            metadata_fields.append(f"Interval {details['interval_minutes']} min")
        elif details.get("time_period"):
            metadata_fields.append("Interval 1 hour")

        if project_name:
            metadata_fields.append(f"Project {project_name}")

        if metadata_fields:
            blocks.append(
                {
                    "type": "context",
                    "elements": [
                        {"type": "mrkdwn", "text": " • ".join(metadata_fields)}
                    ],
                }
            )

        # Send via webhook or bot depending on configuration
        if endpoint_config.channel and endpoint_config.bot_token:
            # Use bot API for channel-specific messages
            return self.send_bot_message(
                channel=endpoint_config.channel,
                text=text,
                blocks=blocks,
                bot_token=endpoint_config.bot_token,
            )
        else:
            # Use webhook
            return await self.send_webhook_message(
                text=text,
                blocks=blocks,
                webhook_url=endpoint_config.webhook_url,
            )

    async def send_braintrust_notification(
        self,
        event_type: str,
        project_name: str,
        details: dict[str, Any],
    ) -> bool:
        """
        Legacy method for backwards compatibility.
        """
        return await self.send_log_event_notification(
            event_type="general",
            project_name=project_name,
            details=details,
            endpoint_config=config.slack_endpoints.get("general"),
        )


# Global slack client instance
slack_client = SlackClient()
