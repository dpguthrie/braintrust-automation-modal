"""Test utilities for webhook endpoints."""

import asyncio
import json
from typing import Any

import httpx


async def test_webhook_endpoint(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Test a webhook endpoint with a given payload."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30.0,
            )

            return {
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "body": response.json()
                if response.headers.get("content-type", "").startswith(
                    "application/json"
                )
                else response.text,
            }

    except httpx.RequestError as e:
        return {
            "error": f"Request failed: {e}",
            "status_code": None,
            "headers": {},
            "body": None,
        }
    except httpx.HTTPStatusError as e:
        return {
            "error": f"HTTP error: {e}",
            "status_code": e.response.status_code,
            "headers": dict(e.response.headers),
            "body": e.response.text,
        }


async def test_health_check(base_url: str):
    """Test the health check endpoint."""
    print("🏥 Testing health check...")

    url = f"{base_url}/health"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=10.0)

        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print("✅ Health check passed")
        else:
            print("❌ Health check failed")

        print(f"Response: {json.dumps(response.json(), indent=2)}")

    except Exception as e:
        print(f"❌ Health check failed with error: {e}")

    print()


# Create a sample Braintrust automation payload
def create_sample_payload(automation_name: str = "Test Automation", count: int = 5):
    """Create a sample Braintrust automation payload."""
    return {
        "organization": {"id": "org_123", "name": "your-organization"},
        "project": {"id": "proj_456", "name": "your-project"},
        "automation": {
            "id": "c5b32408-8568-4bff-9299-8cdd56979b67",
            "name": automation_name,
            "description": f"Test automation for {automation_name}",
            "event_type": "logs",
            "btql_filter": "test_field = true",
            "interval_seconds": 3600,
            "url": "https://braintrust.dev/app/your-organization/p/your-project/configuration/automations",
        },
        "details": {
            "is_test": True,
            "message": f"{automation_name}: {count} logs triggered automation in the last 1 hour",
            "time_start": "2025-05-12T10:00:00.000Z",
            "time_end": "2025-05-12T11:00:00.000Z",
            "count": count,
            "related_logs_url": "https://braintrust.dev/app/your-organization/p/your-project/logs?search=...",
        },
    }


async def test_user_feedback_webhook(base_url: str):
    """Test the user feedback webhook endpoint."""
    print("😞 Testing user feedback webhook...")

    payload = create_sample_payload("Bad User Feedback Alert", 12)
    payload["automation"]["btql_filter"] = "user_feedback = 0 OR rating < 2"
    payload["automation"]["description"] = "Alert when users give negative feedback"
    payload["details"]["message"] = (
        "Bad User Feedback Alert: 12 negative feedback reports in the last 1 hour"
    )

    url = f"{base_url}/webhooks/braintrust/slack/user-feedback"
    result = await test_webhook_endpoint(url, payload)

    print(f"Status: {result.get('status_code')}")
    print(f"Response: {json.dumps(result.get('body'), indent=2)}")
    print()


async def test_errors_webhook(base_url: str):
    """Test the errors webhook endpoint."""
    print("🚨 Testing errors webhook...")

    payload = create_sample_payload("Critical Error Alert", 8)
    payload["automation"]["btql_filter"] = "error = true OR status = 'failed'"
    payload["automation"]["description"] = "Alert when errors occur in the system"
    payload["details"]["message"] = (
        "Critical Error Alert: 8 errors detected in the last 1 hour"
    )

    url = f"{base_url}/webhooks/braintrust/slack/errors"
    result = await test_webhook_endpoint(url, payload)

    print(f"Status: {result.get('status_code')}")
    print(f"Response: {json.dumps(result.get('body'), indent=2)}")
    print()


async def test_performance_webhook(base_url: str):
    """Test the performance webhook endpoint."""
    print("⚡ Testing performance webhook...")

    payload = create_sample_payload("Slow Response Alert", 15)
    payload["automation"]["btql_filter"] = "response_time > 5000 OR latency > 2.0"
    payload["automation"]["description"] = "Alert when responses are too slow"
    payload["details"]["message"] = (
        "Slow Response Alert: 15 slow responses detected in the last 1 hour"
    )

    url = f"{base_url}/webhooks/braintrust/slack/performance"
    result = await test_webhook_endpoint(url, payload)

    print(f"Status: {result.get('status_code')}")
    print(f"Response: {json.dumps(result.get('body'), indent=2)}")
    print()


async def test_general_webhook(base_url: str):
    """Test the general webhook endpoint."""
    print("🤖 Testing general webhook...")

    payload = create_sample_payload("Custom Alert", 3)
    payload["automation"]["btql_filter"] = "custom_field = 'alert_worthy'"
    payload["automation"]["description"] = "Custom automation for specific events"

    url = f"{base_url}/webhooks/braintrust/slack/general"
    result = await test_webhook_endpoint(url, payload)

    print(f"Status: {result.get('status_code')}")
    print(f"Response: {json.dumps(result.get('body'), indent=2)}")
    print()


async def test_legacy_webhook(base_url: str):
    """Test the legacy webhook endpoint."""
    print("🔄 Testing legacy webhook endpoint...")

    payload = create_sample_payload("Legacy Test", 1)

    url = f"{base_url}/webhooks/braintrust/general"
    result = await test_webhook_endpoint(url, payload)

    print(f"Status: {result.get('status_code')}")
    print(f"Response: {json.dumps(result.get('body'), indent=2)}")
    print()


async def test_endpoints_info(base_url: str):
    """Test the endpoints information route."""
    print("📋 Testing endpoints info...")

    url = f"{base_url}/webhooks/braintrust/endpoints"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=10.0)

        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print("✅ Endpoints info retrieved")
            endpoints_info = response.json()
            print("\n📌 Available endpoints:")
            for name, info in endpoints_info["available_endpoints"].items():
                print(f"  • {name}: {info['url']}")
                print(f"    {info['description']}")
                print(f"    Example BTQL: {info['example_btql']}")

                # Show notification status
                slack_enabled = info.get("slack_config") is not None
                pagerduty_enabled = info.get("pagerduty_config") is not None
                notifications = []
                if slack_enabled:
                    notifications.append("Slack")
                if pagerduty_enabled:
                    notifications.append("PagerDuty")
                print(
                    f"    Notifications: {', '.join(notifications) if notifications else 'None configured'}"
                )
                print()

            print(
                f"💡 Notification types: {endpoints_info.get('notification_types', {})}"
            )
        else:
            print("❌ Failed to get endpoints info")

        print()

    except Exception as e:
        print(f"❌ Endpoints info failed with error: {e}")
        print()


async def test_null_description_webhook(base_url: str):
    """Test webhook with null description (like real Braintrust webhooks)."""
    print("🔍 Testing webhook with null description...")

    payload = create_sample_payload("Test Null Description", 2)
    payload["automation"]["description"] = (
        None  # This mimics the real Braintrust payload
    )

    url = f"{base_url}/webhooks/braintrust/slack/general"
    result = await test_webhook_endpoint(url, payload)

    print(f"Status: {result.get('status_code')}")
    print(f"Response: {json.dumps(result.get('body'), indent=2)}")
    print()


async def main():
    """Run all webhook tests."""
    # Default to local testing, but can be changed to Modal URL
    base_url = "http://localhost:8000"

    print("🚀 Starting webhook endpoint tests...")
    print(f"Testing against: {base_url}")
    print("=" * 50)

    try:
        await test_health_check(base_url)
        await test_endpoints_info(base_url)
        await test_user_feedback_webhook(base_url)
        await test_errors_webhook(base_url)
        await test_performance_webhook(base_url)
        await test_general_webhook(base_url)
        await test_legacy_webhook(base_url)
        await test_null_description_webhook(base_url)  # Test the fix

        print("✅ All tests completed!")
        print("\n📝 Next steps:")
        print("  1. Configure your Slack webhook URLs in environment variables")
        print(
            "  2. Configure PagerDuty integration keys for critical alerts (optional)"
        )
        print("  3. Deploy to Modal: modal deploy src.app")
        print("  4. Set up Braintrust automations with the appropriate endpoint URLs")
        print("  5. Test with real data from Braintrust")
        print("\n💡 PagerDuty setup:")
        print("  - Set PAGERDUTY_ERRORS_INTEGRATION_KEY for critical error alerts")
        print(
            "  - Set PAGERDUTY_USER_FEEDBACK_INTEGRATION_KEY for user feedback issues"
        )
        print(
            "  - Get integration keys from PagerDuty → Services → Integration → Events API v2"
        )

    except Exception as e:
        print(f"❌ Test failed with error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
