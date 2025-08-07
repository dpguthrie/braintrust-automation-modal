"""PagerDuty integration for creating incidents and alerts."""

import logging
from datetime import datetime
from typing import Any, Optional

import httpx

from src.config import PagerDutyEndpointConfig

logger = logging.getLogger(__name__)


class PagerDutyClient:
    """Client for sending PagerDuty alerts and creating incidents."""

    def __init__(self):
        self.events_api_url = "https://events.pagerduty.com/v2/enqueue"

    async def send_event(
        self,
        integration_key: str,
        event_action: str,
        payload: dict[str, Any],
        dedup_key: Optional[str] = None,
    ) -> bool:
        """
        Send an event to PagerDuty Events API.

        Args:
            integration_key: PagerDuty integration key
            event_action: trigger, acknowledge, or resolve
            payload: Event payload data
            dedup_key: Deduplication key to group related events

        Returns:
            bool: True if event was sent successfully
        """
        event_data = {
            "routing_key": integration_key,
            "event_action": event_action,
            "payload": payload,
        }

        if dedup_key:
            event_data["dedup_key"] = dedup_key

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.events_api_url,
                    json=event_data,
                    headers={"Content-Type": "application/json"},
                    timeout=30.0,
                )
                response.raise_for_status()

                result = response.json()
                logger.info(
                    f"Successfully sent PagerDuty event: {result.get('dedup_key')}"
                )
                return True

        except Exception as e:
            logger.error(f"Failed to send PagerDuty event: {e}")
            return False

    async def send_log_event_notification(
        self,
        event_type: str,
        project_name: str,
        details: dict[str, Any],
        endpoint_config: PagerDutyEndpointConfig,
    ) -> bool:
        """
        Send a formatted PagerDuty incident for a specific log event type.

        Args:
            event_type: The type of log event (user-feedback, errors, etc.)
            project_name: The Braintrust project name
            details: Event details from the webhook
            endpoint_config: PagerDuty configuration for this endpoint

        Returns:
            bool: True if incident was created successfully
        """
        automation_name = details.get("automation_name", f"{event_type.title()} Alert")

        # Create a severity mapping
        severity_map = {"normal": "info", "high": "warning", "critical": "critical"}
        severity = severity_map.get(endpoint_config.severity, endpoint_config.severity)

        # Create summary based on event type
        if event_type == "user-feedback":
            summary = f"🔴 Negative User Feedback Alert: {automation_name}"
        elif event_type == "errors":
            summary = f"🚨 Critical Error Alert: {automation_name}"
        elif event_type == "performance":
            summary = f"⚡ Performance Issue: {automation_name}"
        else:
            summary = f"🤖 Braintrust Alert: {automation_name}"

        # Include count in summary for higher visibility
        if details.get("count"):
            summary += f" ({details['count']} incidents)"

        # Create custom details for PagerDuty
        custom_details = {
            "braintrust_project": project_name,
            "automation_name": automation_name,
            "event_type": event_type,
            "count": details.get("count", 0),
            "btql_filter": details.get("btql_filter", ""),
            "time_period": details.get("time_period", ""),
            "message": details.get("message", ""),
            "is_test": details.get("is_test", "No"),
            "related_logs_url": details.get("related_logs_url", ""),
            "automation_url": details.get("automation_url", ""),
        }

        # Create payload for PagerDuty
        payload = {
            "summary": summary,
            "severity": severity,
            "source": f"braintrust-{project_name}",
            "component": endpoint_config.component,
            "group": endpoint_config.group,
            "class": f"braintrust-{event_type}",
            "custom_details": custom_details,
        }

        # Add links if available
        links = []
        if details.get("related_logs_url"):
            button_text = "View Logs"
            if event_type == "user-feedback":
                button_text = "View Feedback"
            elif event_type == "errors":
                button_text = "View Errors"
            elif event_type == "performance":
                button_text = "View Metrics"

            links.append({"href": details["related_logs_url"], "text": button_text})

        if details.get("automation_url"):
            links.append(
                {"href": details["automation_url"], "text": "Configure Automation"}
            )

        if links:
            payload["links"] = links

        # Create deduplication key to prevent duplicate incidents
        # Group by automation name and time window
        time_window = details.get("time_start", datetime.utcnow().isoformat())[
            :13
        ]  # Hour-level grouping
        dedup_key = (
            f"braintrust-{project_name}-{automation_name}-{time_window}".replace(
                " ", "-"
            ).lower()
        )

        # Send the event
        return await self.send_event(
            integration_key=endpoint_config.integration_key,
            event_action="trigger",
            payload=payload,
            dedup_key=dedup_key,
        )

    async def resolve_incident(
        self,
        integration_key: str,
        dedup_key: str,
        resolution_note: str = "Issue resolved",
    ) -> bool:
        """
        Resolve a PagerDuty incident.

        Args:
            integration_key: PagerDuty integration key
            dedup_key: Deduplication key of the incident to resolve
            resolution_note: Note about the resolution

        Returns:
            bool: True if incident was resolved successfully
        """
        payload = {
            "summary": f"Resolved: {resolution_note}",
            "severity": "info",
            "source": "braintrust-automation",
        }

        return await self.send_event(
            integration_key=integration_key,
            event_action="resolve",
            payload=payload,
            dedup_key=dedup_key,
        )


# Global PagerDuty client instance
pagerduty_client = PagerDutyClient()
