"""Main Modal application for Braintrust webhook endpoints."""

import logging

import modal
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from src.config import config
from src.models import (
    BraintrustWebhookPayload,
    HealthCheckResponse,
    WebhookResponse,
)
from src.pagerduty_client import pagerduty_client
from src.slack_client import slack_client
from src.validation import validate_braintrust_webhook

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create Modal app
app = modal.App("braintrust-automation-webhooks")

# Create FastAPI app
web_app = FastAPI(
    title="Braintrust Automation Webhooks",
    description="Modal endpoints for receiving Braintrust log event webhooks",
    version="0.1.0",
)

# Modal image with required dependencies
image = modal.Image.debian_slim(python_version="3.11").pip_install(
    "fastapi>=0.100.0",
    "slack-sdk>=3.21.0",
    "pydantic>=2.0.0",
    "httpx>=0.24.0",
    "cryptography>=41.0.0",
    "python-multipart>=0.0.6",  # Required for form parsing
)


@web_app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint."""
    return HealthCheckResponse()


def create_log_event_endpoint(event_type: str, description: str):
    """
    Helper function to create a webhook endpoint for a specific log event type.

    Args:
        event_type: The event type (e.g., 'user-feedback', 'errors')
        description: Human-readable description for the endpoint
    """

    async def webhook_handler(request: Request):
        try:
            # Validate the webhook request
            await validate_braintrust_webhook(request)

            # Parse the payload
            body = await request.json()
            payload = BraintrustWebhookPayload(**body)

            logger.info(f"Received {event_type} webhook: {payload.automation.name}")

            # Get the endpoint configuration
            endpoint_config = config.slack_endpoints.get(event_type)
            if not endpoint_config:
                logger.warning(f"No configuration found for event type: {event_type}")
                endpoint_config = config.slack_endpoints.get("general")

            # Create event details
            details = {
                "automation_name": payload.automation.name,
                "organization": payload.organization.name,
                "project": payload.project.name,
                "event_type": payload.automation.event_type,
                "message": payload.details.message,
                "count": payload.details.count,
                "time_period": f"{payload.details.time_start} to {payload.details.time_end}",
                "btql_filter": payload.automation.btql_filter,
                "is_test": "Yes" if payload.details.is_test else "No",
                "related_logs_url": payload.details.related_logs_url,
                "automation_url": payload.automation.url,
                "interval_minutes": payload.automation.interval_seconds // 60,
            }

            # Send notifications (Slack + PagerDuty if configured)
            notification_results = []

            # Always try Slack first
            slack_success = await slack_client.send_log_event_notification(
                event_type=event_type,
                project_name=payload.project.name,
                details=details,
                endpoint_config=endpoint_config,
            )
            notification_results.append(("slack", slack_success))

            if not slack_success:
                logger.warning(f"Failed to send Slack notification for {event_type}")

            # Send PagerDuty notification if configured
            pagerduty_config = config.pagerduty_endpoints.get(event_type)
            if pagerduty_config and pagerduty_config.integration_key:
                pagerduty_success = await pagerduty_client.send_log_event_notification(
                    event_type=event_type,
                    project_name=payload.project.name,
                    details=details,
                    endpoint_config=pagerduty_config,
                )
                notification_results.append(("pagerduty", pagerduty_success))

                if not pagerduty_success:
                    logger.warning(
                        f"Failed to send PagerDuty notification for {event_type}"
                    )
            else:
                logger.debug(f"No PagerDuty configuration found for {event_type}")

            # Log notification results
            successful_notifications = [
                name for name, success in notification_results if success
            ]
            failed_notifications = [
                name for name, success in notification_results if not success
            ]

            if successful_notifications:
                logger.info(
                    f"Successfully sent {event_type} notifications to: {', '.join(successful_notifications)}"
                )
            if failed_notifications:
                logger.error(
                    f"Failed to send {event_type} notifications to: {', '.join(failed_notifications)}"
                )

            return WebhookResponse(
                success=True,
                message=f"Processed {event_type} event '{payload.automation.name}' successfully. Notifications sent to: {', '.join(successful_notifications) if successful_notifications else 'none'}",
            )

        except Exception as e:
            logger.error(f"Error processing {event_type} webhook: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    # Set the function name and docstring dynamically
    webhook_handler.__name__ = f"{event_type.replace('-', '_')}_webhook"
    webhook_handler.__doc__ = f"Webhook endpoint for {description}."

    return webhook_handler


# Create specific endpoints for different log event types
@web_app.post("/alerts/slack/user-feedback", response_model=WebhookResponse)
async def user_feedback_webhook(request: Request):
    """Webhook endpoint for user feedback events (negative ratings, bad feedback)."""
    return await create_log_event_endpoint("user-feedback", "user feedback events")(
        request
    )


@web_app.post("/alerts/slack/errors", response_model=WebhookResponse)
async def errors_webhook(request: Request):
    """Webhook endpoint for error events (exceptions, failures, bugs)."""
    return await create_log_event_endpoint("errors", "error events")(request)


@web_app.post("/alerts/slack/performance", response_model=WebhookResponse)
async def performance_webhook(request: Request):
    """Webhook endpoint for performance issues (slow responses, high latency)."""
    return await create_log_event_endpoint("performance", "performance issues")(request)


@web_app.post("/alerts/slack/general", response_model=WebhookResponse)
async def general_webhook(request: Request):
    """General webhook endpoint for other log events."""
    return await create_log_event_endpoint("general", "general log events")(request)


# Legacy endpoint for backwards compatibility
@web_app.post("/webhooks/braintrust/general", response_model=WebhookResponse)
async def legacy_general_webhook(request: Request):
    """Legacy general webhook endpoint (redirects to new general endpoint)."""
    logger.info("Using legacy endpoint, consider migrating to /alerts/slack/general")
    return await general_webhook(request)


@web_app.post("/slack/interactive")
async def slack_interactive_endpoint(request: Request):
    """
    Handle Slack interactive component requests (button clicks).
    Returns silent responses - no user-visible messages.
    """
    try:
        # Parse the form data from Slack
        form_data = await request.form()
        payload_str = form_data.get("payload")

        if not payload_str:
            raise HTTPException(status_code=400, detail="No payload provided")

        import json

        try:
            payload = json.loads(payload_str)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON payload: {e}")
            logger.error(f"Raw payload: {payload_str}")
            raise HTTPException(status_code=400, detail="Invalid JSON payload")

        # Extract relevant information for logging only
        actions = payload.get("actions", [])
        if actions:
            action_id = actions[0].get("action_id", "url_button")
        else:
            action_id = "url_button"

        user = payload.get("user", {})
        user_name = user.get("name", "unknown")

        # Log the interaction (for analytics) but don't show messages to user
        logger.info(f"URL button clicked: {action_id} by user {user_name}")

        # Return silent acknowledgment - no visible message to user
        return {}

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error handling Slack interactive request: {e}")
        # Even errors should be silent to avoid user-visible messages
        return {}


# Custom error handler
@web_app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom error handler for HTTP exceptions."""
    logger.error(f"HTTP exception: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.detail,
            "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
        },
    )


# Route to show available endpoints
@web_app.get("/webhooks/braintrust/endpoints")
async def list_endpoints():
    """List all available webhook endpoints."""
    endpoints = {
        "user_feedback": {
            "url": "/alerts/slack/user-feedback",
            "description": "For negative user feedback, poor ratings",
            "example_btql": "user_feedback = 0 OR rating < 3",
            "slack_config": config.slack_endpoints.get("user-feedback", {}).dict()
            if config.slack_endpoints.get("user-feedback")
            else None,
            "pagerduty_config": config.pagerduty_endpoints.get(
                "user-feedback", {}
            ).dict()
            if config.pagerduty_endpoints.get("user-feedback")
            else None,
        },
        "errors": {
            "url": "/alerts/slack/errors",
            "description": "For application errors, exceptions, failures",
            "example_btql": "error = true OR status = 'failed'",
            "slack_config": config.slack_endpoints.get("errors", {}).dict()
            if config.slack_endpoints.get("errors")
            else None,
            "pagerduty_config": config.pagerduty_endpoints.get("errors", {}).dict()
            if config.pagerduty_endpoints.get("errors")
            else None,
        },
        "performance": {
            "url": "/alerts/slack/performance",
            "description": "For slow responses, high latency, performance issues",
            "example_btql": "response_time > 5000 OR latency > 2.0",
            "slack_config": config.slack_endpoints.get("performance", {}).dict()
            if config.slack_endpoints.get("performance")
            else None,
            "pagerduty_config": config.pagerduty_endpoints.get("performance", {}).dict()
            if config.pagerduty_endpoints.get("performance")
            else None,
        },
        "general": {
            "url": "/alerts/slack/general",
            "description": "For general log events and custom automations",
            "example_btql": "custom_field = 'alert_worthy'",
            "slack_config": config.slack_endpoints.get("general", {}).dict()
            if config.slack_endpoints.get("general")
            else None,
            "pagerduty_config": config.pagerduty_endpoints.get("general", {}).dict()
            if config.pagerduty_endpoints.get("general")
            else None,
        },
    }

    return {
        "available_endpoints": endpoints,
        "usage": "Configure your Braintrust automation to point to the appropriate endpoint URL for your event type",
        "base_url": "https://your-modal-url.modal.run",
        "notification_types": {
            "slack": "Always enabled if webhook URL configured",
            "pagerduty": "Enabled when integration key is provided for the event type",
        },
    }


# Mount the FastAPI app on Modal
@app.function(
    image=image,
    secrets=[
        modal.Secret.from_name("braintrust-webhook-secrets"),
    ],
    scaledown_window=300,  # 5 minutes (updated parameter name)
    timeout=60,  # 1 minute per request
)
@modal.asgi_app()
def fastapi_app():
    """Modal ASGI app serving the FastAPI endpoints."""
    return web_app


if __name__ == "__main__":
    # For local testing
    import uvicorn

    uvicorn.run(web_app, host="0.0.0.0", port=8000)
