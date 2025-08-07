"""Configuration management for the Braintrust automation webhook service."""

import os
from typing import Optional

from pydantic import BaseModel


class SlackEndpointConfig(BaseModel):
    """Configuration for a specific Slack endpoint."""

    webhook_url: Optional[str] = None
    bot_token: Optional[str] = None
    channel: Optional[str] = None  # For bot token usage
    mention_users: list[str] = []  # Users to mention (@channel, @here, or user IDs)
    custom_emoji: str = "🤖"  # Custom emoji for this event type
    priority: str = "normal"  # normal, high, critical


class EmailEndpointConfig(BaseModel):
    """Configuration for email notifications."""

    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    username: str
    password: str  # Should come from secrets
    from_email: str
    to_emails: list[str] = []
    cc_emails: list[str] = []
    priority: str = "normal"


class PagerDutyEndpointConfig(BaseModel):
    """Configuration for PagerDuty alerts."""

    integration_key: str  # PagerDuty integration key
    severity: str = "info"  # info, warning, error, critical
    component: str = "braintrust-logs"
    group: str = "production"


class TeamsEndpointConfig(BaseModel):
    """Configuration for Microsoft Teams."""

    webhook_url: str
    card_theme_color: str = "0076D7"  # Blue for normal, red for critical
    priority: str = "normal"


class EndpointConfig(BaseModel):
    """Combined configuration for all notification types."""

    slack: Optional[SlackEndpointConfig] = None
    email: Optional[EmailEndpointConfig] = None
    pagerduty: Optional[PagerDutyEndpointConfig] = None
    teams: Optional[TeamsEndpointConfig] = None

    # Which notification types to use for this event
    enabled_notifications: list[str] = ["slack"]  # ["slack", "email", "pagerduty"]


class Config(BaseModel):
    """Application configuration."""

    # Default Slack configuration (fallback)
    slack_webhook_url: Optional[str] = None
    slack_bot_token: Optional[str] = None

    # Specific endpoint configurations
    slack_endpoints: dict[str, SlackEndpointConfig] = {}
    pagerduty_endpoints: dict[str, PagerDutyEndpointConfig] = {}

    # Braintrust webhook validation (placeholder for when available)
    braintrust_webhook_secret: Optional[str] = None

    # Modal configuration
    modal_environment: str = "main"

    # General settings
    debug: bool = False

    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables."""
        config = cls(
            slack_webhook_url=os.getenv("SLACK_WEBHOOK_URL"),
            slack_bot_token=os.getenv("SLACK_BOT_TOKEN"),
            braintrust_webhook_secret=os.getenv("BRAINTRUST_WEBHOOK_SECRET"),
            modal_environment=os.getenv("MODAL_ENVIRONMENT", "main"),
            debug=os.getenv("DEBUG", "false").lower() == "true",
        )

        # Load endpoint-specific configurations
        config.slack_endpoints = {
            "user-feedback": SlackEndpointConfig(
                webhook_url=os.getenv("SLACK_USER_FEEDBACK_WEBHOOK_URL")
                or config.slack_webhook_url,
                bot_token=os.getenv("SLACK_USER_FEEDBACK_BOT_TOKEN")
                or config.slack_bot_token,
                channel=os.getenv("SLACK_USER_FEEDBACK_CHANNEL"),
                mention_users=os.getenv("SLACK_USER_FEEDBACK_MENTIONS", "").split(",")
                if os.getenv("SLACK_USER_FEEDBACK_MENTIONS")
                else [],
                custom_emoji="😞",
                priority="high",
            ),
            "errors": SlackEndpointConfig(
                webhook_url=os.getenv("SLACK_ERRORS_WEBHOOK_URL")
                or config.slack_webhook_url,
                bot_token=os.getenv("SLACK_ERRORS_BOT_TOKEN") or config.slack_bot_token,
                channel=os.getenv("SLACK_ERRORS_CHANNEL"),
                mention_users=os.getenv("SLACK_ERRORS_MENTIONS", "").split(",")
                if os.getenv("SLACK_ERRORS_MENTIONS")
                else [],
                custom_emoji="🚨",
                priority="critical",
            ),
            "performance": SlackEndpointConfig(
                webhook_url=os.getenv("SLACK_PERFORMANCE_WEBHOOK_URL")
                or config.slack_webhook_url,
                bot_token=os.getenv("SLACK_PERFORMANCE_BOT_TOKEN")
                or config.slack_bot_token,
                channel=os.getenv("SLACK_PERFORMANCE_CHANNEL"),
                mention_users=os.getenv("SLACK_PERFORMANCE_MENTIONS", "").split(",")
                if os.getenv("SLACK_PERFORMANCE_MENTIONS")
                else [],
                custom_emoji="⚡",
                priority="normal",
            ),
            "general": SlackEndpointConfig(
                webhook_url=config.slack_webhook_url,
                bot_token=config.slack_bot_token,
                channel=os.getenv("SLACK_GENERAL_CHANNEL"),
                mention_users=[],
                custom_emoji="🤖",
                priority="normal",
            ),
        }

        # Load PagerDuty endpoint configurations
        config.pagerduty_endpoints = {
            "user-feedback": PagerDutyEndpointConfig(
                integration_key=os.getenv(
                    "PAGERDUTY_USER_FEEDBACK_INTEGRATION_KEY", ""
                ),
                severity="warning",  # High priority for user feedback
                component="user-experience",
                group="product-team",
            )
            if os.getenv("PAGERDUTY_USER_FEEDBACK_INTEGRATION_KEY")
            else None,
            "errors": PagerDutyEndpointConfig(
                integration_key=os.getenv("PAGERDUTY_ERRORS_INTEGRATION_KEY", ""),
                severity="critical",  # Critical for errors
                component="application",
                group="engineering",
            )
            if os.getenv("PAGERDUTY_ERRORS_INTEGRATION_KEY")
            else None,
            "performance": PagerDutyEndpointConfig(
                integration_key=os.getenv("PAGERDUTY_PERFORMANCE_INTEGRATION_KEY", ""),
                severity="warning",  # Warning for performance
                component="infrastructure",
                group="platform-team",
            )
            if os.getenv("PAGERDUTY_PERFORMANCE_INTEGRATION_KEY")
            else None,
            "general": PagerDutyEndpointConfig(
                integration_key=os.getenv("PAGERDUTY_GENERAL_INTEGRATION_KEY", ""),
                severity="info",
                component="braintrust-logs",
                group="production",
            )
            if os.getenv("PAGERDUTY_GENERAL_INTEGRATION_KEY")
            else None,
        }

        # Remove None values
        config.pagerduty_endpoints = {
            k: v for k, v in config.pagerduty_endpoints.items() if v is not None
        }

        return config


# Global config instance
config = Config.from_env()


# Environment variables template (add these to your .env file):
ENV_TEMPLATE = """
# Default Slack Integration (fallback)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token

# User Feedback Alerts (bad ratings, negative feedback)
SLACK_USER_FEEDBACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/FEEDBACK/WEBHOOK
SLACK_USER_FEEDBACK_CHANNEL=#user-feedback
SLACK_USER_FEEDBACK_MENTIONS=@channel

# Error Alerts (exceptions, failures)
SLACK_ERRORS_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/ERRORS/WEBHOOK
SLACK_ERRORS_CHANNEL=#alerts
SLACK_ERRORS_MENTIONS=@here,U123456789

# Performance Issues (slow responses, high latency)
SLACK_PERFORMANCE_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/PERFORMANCE/WEBHOOK
SLACK_PERFORMANCE_CHANNEL=#performance
SLACK_PERFORMANCE_MENTIONS=

# General notifications
SLACK_GENERAL_CHANNEL=#general

# PagerDuty Integration Keys (get these from your PagerDuty service integrations)
PAGERDUTY_USER_FEEDBACK_INTEGRATION_KEY=your-user-feedback-integration-key
PAGERDUTY_ERRORS_INTEGRATION_KEY=your-errors-integration-key
PAGERDUTY_PERFORMANCE_INTEGRATION_KEY=your-performance-integration-key
PAGERDUTY_GENERAL_INTEGRATION_KEY=your-general-integration-key

# Braintrust Webhook Validation (when available)
BRAINTRUST_WEBHOOK_SECRET=your-braintrust-webhook-secret

# Modal Configuration
MODAL_ENVIRONMENT=main

# Debug mode
DEBUG=false
"""
