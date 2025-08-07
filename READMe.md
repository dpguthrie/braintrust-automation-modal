# Braintrust Automation Modal Webhooks

A Modal-based webhook service for receiving and processing Braintrust automation events, with integrated Slack notifications.

## Features

- 🚀 **Serverless deployment** on Modal with auto-scaling
- 🔔 **Slack integration** with rich message formatting using Slack Block Kit
- 🔒 **Request validation** placeholder for Braintrust webhook signatures
- 📊 **Multiple webhook endpoints** for different event types
- 🏥 **Health monitoring** with built-in health check endpoint
- 🧪 **Testing utilities** for development and validation

## Architecture

```
Braintrust Automation → Modal Webhook Endpoints → Slack Notifications
```

### Available Endpoints

- **Health Check**: `GET /health`
- **General Webhook**: `POST /webhooks/braintrust/general`
- **Experiment Completed**: `POST /webhooks/braintrust/experiment-completed`
- **Evaluation Completed**: `POST /webhooks/braintrust/evaluation-completed`  
- **Dataset Updated**: `POST /webhooks/braintrust/dataset-updated`

## Setup

### Prerequisites

- Python 3.9+
- [uv](https://docs.astral.sh/uv/) for package management
- [Modal](https://modal.com/) account and CLI
- Slack webhook URL or bot token

### 1. Install Dependencies

```bash
uv sync
```

### 2. Configure Environment Variables

Create a `.env` file in the project root with the following variables:

```bash
# Slack Integration (choose one or both)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token

# Braintrust Webhook Validation (when available)
BRAINTRUST_WEBHOOK_SECRET=your-braintrust-webhook-secret

# Modal Configuration
MODAL_ENVIRONMENT=main

# Debug mode
DEBUG=false
```

### 3. Set up Modal Secrets

Create a Modal secret with your environment variables:

```bash
modal secret create braintrust-webhook-secrets \
    SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK \
    SLACK_BOT_TOKEN=xoxb-your-slack-bot-token \
    BRAINTRUST_WEBHOOK_SECRET=your-secret-if-available
```

### 4. Deploy to Modal

```bash
modal deploy src.app
```

After deployment, Modal will provide you with endpoint URLs like:
```
https://your-username--braintrust-automation-webhooks-fastapi-app.modal.run
```

## Usage

### Slack Webhook Setup

1. **Incoming Webhooks** (Recommended for simple notifications):
   - Go to your Slack workspace settings
   - Navigate to Apps → Incoming Webhooks
   - Create a new webhook and copy the URL
   - Add the URL to your `.env` file as `SLACK_WEBHOOK_URL`

2. **Bot Token** (For advanced features):
   - Create a Slack app at [api.slack.com](https://api.slack.com/apps)
   - Add bot token scopes: `chat:write`, `chat:write.public`
   - Install the app to your workspace
   - Copy the bot token to your `.env` file as `SLACK_BOT_TOKEN`

### Configure Braintrust Automations

In your Braintrust project settings:

1. Go to **Automations** section
2. Create a new automation rule
3. Set the webhook URL to your Modal endpoint:
   ```
   https://your-username--braintrust-automation-webhooks-fastapi-app.modal.run/webhooks/braintrust/general
   ```
4. Configure the events you want to receive

### Example Webhook Payloads

#### Braintrust Automation Webhook (Actual Format)
```json
{
  "organization": {
    "id": "org_123",
    "name": "your-organization"
  },
  "project": {
    "id": "proj_456",
    "name": "your-project"
  },
  "automation": {
    "id": "c5b32408-8568-4bff-9299-8cdd56979b67",
    "name": "High-Priority Factuality",
    "description": "Alert on factuality scores for logs with priority 0 in metadata",
    "event_type": "logs",
    "btql_filter": "metadata.priority = 0 AND scores.Factuality < 0.9",
    "interval_seconds": 3600,
    "url": "https://braintrust.dev/app/your-organization/p/your-project/configuration/automations?aid=c5b32408-8568-4bff-9299-8cdd56979b67"
  },
  "details": {
    "is_test": false,
    "message": "High-Priority Factuality: 5 logs triggered automation in the last 1 hour",
    "time_start": "2025-05-12T10:00:00.000Z",
    "time_end": "2025-05-12T11:00:00.000Z",
    "count": 5,
    "related_logs_url": "https://braintrust.dev/app/your-organization/p/your-project/logs?search=..."
  }
}
```

#### Legacy Event Format (For Testing)
```json
{
  "event_type": "custom_event",
  "project_name": "My ML Project",
  "timestamp": "2024-01-15T10:30:00Z",
  "data": {
    "custom_field": "value"
  }
}
```

## Development

### Local Testing

1. **Start the development server**:
```bash
uv run python src/app.py
```

2. **Run the test suite**:
```bash
uv run python src/test_webhook.py
```

### Project Structure

```
src/
├── __init__.py
├── app.py              # Main Modal application
├── config.py           # Configuration management
├── models.py           # Pydantic models
├── slack_client.py     # Slack integration
├── validation.py       # Webhook validation
└── test_webhook.py     # Testing utilities
run_local.py            # Local development server
scripts/deploy.py       # Deployment helper
```

### Adding New Endpoints

1. **Define the payload model** in `src/models.py`:
```python
class CustomEventPayload(BraintrustWebhookPayload):
    custom_field: str = Field(..., description="Custom field")
```

2. **Add the endpoint** in `src/app.py`:
```python
@web_app.post("/webhooks/braintrust/custom-event")
async def custom_event_webhook(request: Request):
    await validate_braintrust_webhook(request)
    body = await request.json()
    payload = CustomEventPayload(**body)
    # Process the event...
```

## Request Validation

The service includes a placeholder validation system in `src/validation.py`. When Braintrust provides webhook signing information, update the `validate_braintrust_webhook` function with the proper signature verification logic.

Currently, the validation:
- Logs warnings when no secret is configured
- Allows requests during development
- Provides a framework for proper HMAC signature verification

## Monitoring and Logging

- **Health Check**: Use `GET /health` to monitor service availability
- **Logging**: All requests and errors are logged with appropriate levels
- **Error Handling**: Custom error handlers provide structured error responses

## Slack Message Examples

The service sends rich Slack notifications using Block Kit:

![Slack notification example showing experiment completion with details like project name, experiment ID, score, and timestamp]

## Contributing

1. Follow the existing code structure and patterns
2. Add type hints for all functions
3. Update tests when adding new endpoints
4. Update this README with any new features

## Troubleshooting

### Common Issues

1. **Slack messages not sending**:
   - Verify your webhook URL or bot token
   - Check Modal logs for error details
   - Test with the provided test script

2. **Modal deployment fails**:
   - Ensure all dependencies are in `pyproject.toml`
   - Check that secrets are properly configured
   - Verify Modal CLI is authenticated

3. **Webhook validation errors**:
   - Currently validation is permissive during development
   - Check logs for signature mismatch details
   - Ensure `BRAINTRUST_WEBHOOK_SECRET` is properly set

### Getting Help

- Check Modal logs: `modal logs braintrust-automation-webhooks`
- Test endpoints locally with the test script
- Review the Slack API documentation for formatting issues

## License

MIT License - see LICENSE file for details.
