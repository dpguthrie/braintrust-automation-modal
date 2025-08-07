"""Pydantic models for webhook payloads and responses."""

from datetime import datetime
from typing import Any, ClassVar, Optional

from pydantic import BaseModel, Field


class BraintrustOrganization(BaseModel):
    """Braintrust organization information."""

    id: str = Field(..., description="Organization ID")
    name: str = Field(..., description="Organization name")


class BraintrustProject(BaseModel):
    """Braintrust project information."""

    id: str = Field(..., description="Project ID")
    name: str = Field(..., description="Project name")


class BraintrustAutomation(BaseModel):
    """Braintrust automation information."""

    id: str = Field(..., description="Automation ID")
    name: str = Field(..., description="Automation name")
    description: Optional[str] = Field(None, description="Automation description")
    event_type: str = Field(..., description="Event type (e.g., 'logs')")
    btql_filter: str = Field(..., description="BTQL filter used for the automation")
    interval_seconds: int = Field(..., description="Automation interval in seconds")
    url: str = Field(..., description="URL to view the automation in Braintrust")


class BraintrustAutomationDetails(BaseModel):
    """Details about what triggered the automation."""

    is_test: bool = Field(..., description="Whether this is a test automation")
    message: str = Field(
        ..., description="Human-readable message about what was triggered"
    )
    time_start: str = Field(
        ..., description="Start time of the period that triggered the automation"
    )
    time_end: str = Field(
        ..., description="End time of the period that triggered the automation"
    )
    count: int = Field(..., description="Number of items that triggered the automation")
    related_logs_url: str = Field(
        ..., description="URL to view the logs that triggered this automation"
    )


class BraintrustWebhookPayload(BaseModel):
    """
    Complete Braintrust webhook payload structure.
    """

    organization: BraintrustOrganization = Field(
        ..., description="Organization information"
    )
    project: BraintrustProject = Field(..., description="Project information")
    automation: BraintrustAutomation = Field(
        ..., description="Automation that triggered this webhook"
    )
    details: BraintrustAutomationDetails = Field(
        ..., description="Details about what triggered the automation"
    )

    class Config:
        json_encoders: ClassVar[dict] = {
            datetime: lambda v: v.isoformat() if v else None
        }


# Legacy models for backwards compatibility (can be removed if not needed)
class LegacyBraintrustWebhookPayload(BaseModel):
    """
    Legacy model for simpler webhook payloads (for testing/backwards compatibility).
    """

    event_type: str = Field(..., description="The type of event")
    project_id: Optional[str] = Field(None, description="Braintrust project ID")
    project_name: Optional[str] = Field(None, description="Braintrust project name")
    timestamp: Optional[datetime] = Field(None, description="Event timestamp")
    data: Optional[dict[str, Any]] = Field(None, description="Event-specific data")

    class Config:
        json_encoders: ClassVar[dict] = {
            datetime: lambda v: v.isoformat() if v else None
        }


class ExperimentCompletedPayload(LegacyBraintrustWebhookPayload):
    """Payload for experiment completion events."""

    experiment_id: str = Field(..., description="Experiment ID")
    experiment_name: str = Field(..., description="Experiment name")
    score: Optional[float] = Field(None, description="Overall experiment score")
    num_examples: Optional[int] = Field(
        None, description="Number of examples evaluated"
    )
    status: str = Field(..., description="Experiment status")


class EvaluationCompletedPayload(LegacyBraintrustWebhookPayload):
    """Payload for evaluation completion events."""

    evaluation_id: str = Field(..., description="Evaluation ID")
    evaluation_name: str = Field(..., description="Evaluation name")
    results: Optional[dict[str, Any]] = Field(None, description="Evaluation results")


class DatasetUpdatedPayload(LegacyBraintrustWebhookPayload):
    """Payload for dataset update events."""

    dataset_id: str = Field(..., description="Dataset ID")
    dataset_name: str = Field(..., description="Dataset name")
    change_type: str = Field(
        ..., description="Type of change (created, updated, deleted)"
    )
    num_records: Optional[int] = Field(None, description="Number of records in dataset")


class WebhookResponse(BaseModel):
    """Standard response model for webhook endpoints."""

    success: bool = Field(
        ..., description="Whether the webhook was processed successfully"
    )
    message: str = Field(..., description="Response message")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Response timestamp"
    )

    class Config:
        json_encoders: ClassVar[dict] = {datetime: lambda v: v.isoformat()}


class HealthCheckResponse(BaseModel):
    """Response model for health check endpoint."""

    status: str = Field("healthy", description="Health status")
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Check timestamp"
    )
    version: str = Field("0.1.0", description="Application version")

    class Config:
        json_encoders: ClassVar[dict] = {datetime: lambda v: v.isoformat()}
