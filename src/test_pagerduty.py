"""Standalone test for PagerDuty integration."""

import asyncio
import os
from datetime import datetime

from src.config import PagerDutyEndpointConfig
from src.pagerduty_client import PagerDutyClient


async def test_pagerduty_integration():
    """Test PagerDuty integration with a sample event."""

    # This is a test integration key - replace with your actual key
    test_integration_key = os.getenv("PAGERDUTY_TEST_INTEGRATION_KEY")

    if not test_integration_key:
        print("❌ No PAGERDUTY_TEST_INTEGRATION_KEY environment variable found")
        print("💡 To test PagerDuty:")
        print("  1. Go to PagerDuty → Services → Your Service → Integrations")
        print("  2. Add 'Events API v2' integration")
        print("  3. Copy the Integration Key")
        print("  4. Set: export PAGERDUTY_TEST_INTEGRATION_KEY=your-key-here")
        print("  5. Run this test again")
        return

    print("🚨 Testing PagerDuty integration...")
    print(f"Using integration key: {test_integration_key[:8]}...")

    # Create PagerDuty client and config
    client = PagerDutyClient()
    config = PagerDutyEndpointConfig(
        integration_key=test_integration_key,
        severity="critical",
        component="braintrust-logs",
        group="test-group",
    )

    # Create sample event details (simulating a Braintrust webhook)
    details = {
        "automation_name": "Test Critical Error Alert",
        "event_type": "logs",
        "message": "Test Critical Error Alert: 5 errors detected in the last 1 hour",
        "count": 5,
        "time_start": "2025-06-08T21:00:00.000Z",
        "time_end": "2025-06-08T22:00:00.000Z",
        "btql_filter": "error = true AND severity = 'critical'",
        "is_test": "Yes",
        "related_logs_url": "https://braintrust.dev/app/test-org/p/test-project/logs?search=errors",
        "automation_url": "https://braintrust.dev/app/test-org/p/test-project/configuration/automations",
    }

    try:
        # Send test incident
        print("📡 Sending test incident to PagerDuty...")
        success = await client.send_log_event_notification(
            event_type="errors",
            project_name="test-project",
            details=details,
            endpoint_config=config,
        )

        if success:
            print("✅ Successfully created PagerDuty incident!")
            print("💡 Check your PagerDuty dashboard for the new incident")
            print("📱 You should receive notifications based on your escalation policy")

            # Optionally resolve the incident after a short delay
            print("\n⏳ Waiting 10 seconds before resolving the test incident...")
            await asyncio.sleep(10)

            # Create dedup key for resolution (same as in the client)
            time_window = details.get("time_start", datetime.utcnow().isoformat())[:13]
            dedup_key = f"braintrust-test-project-{details['automation_name']}-{time_window}".replace(
                " ", "-"
            ).lower()

            print("🔄 Resolving test incident...")
            resolve_success = await client.resolve_incident(
                integration_key=test_integration_key,
                dedup_key=dedup_key,
                resolution_note="Test incident resolved automatically",
            )

            if resolve_success:
                print("✅ Test incident resolved successfully!")
            else:
                print("⚠️ Failed to resolve test incident (incident was still created)")

        else:
            print("❌ Failed to create PagerDuty incident")
            print("💡 Check your integration key and PagerDuty service configuration")

    except Exception as e:
        print(f"❌ Error during PagerDuty test: {e}")


async def test_pagerduty_without_key():
    """Test PagerDuty behavior when no integration key is configured."""
    print("\n🔍 Testing PagerDuty behavior without integration key...")

    config = PagerDutyEndpointConfig(
        integration_key="",  # Empty key
        severity="info",
        component="test",
        group="test",
    )

    # This should gracefully fail
    client = PagerDutyClient()
    success = await client.send_log_event_notification(
        event_type="general",
        project_name="test",
        details={"automation_name": "test"},
        endpoint_config=config,
    )

    if not success:
        print("✅ Correctly handled missing integration key")
    else:
        print("⚠️ Unexpected success with empty integration key")


if __name__ == "__main__":
    print("🔧 PagerDuty Integration Test")
    print("=" * 40)

    asyncio.run(test_pagerduty_integration())
    asyncio.run(test_pagerduty_without_key())

    print("\n📋 Summary:")
    print("• PagerDuty incidents include all Braintrust webhook details")
    print("• Automatic deduplication prevents spam (groups by time window)")
    print("• Smart severity mapping (critical errors = critical incidents)")
    print("• Custom components and groups for proper routing")
    print("• Direct links to Braintrust logs and automations")
    print("• Contextual summaries based on event type")
