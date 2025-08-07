"""Webhook request validation utilities."""

import hashlib
import hmac
import logging

from fastapi import HTTPException, Request

from src.config import config

logger = logging.getLogger(__name__)


async def validate_braintrust_webhook(request: Request) -> bool:
    """
    Validate that the webhook request is from Braintrust.

    This is a placeholder implementation. Update when Braintrust
    provides webhook signing information.

    Args:
        request: The incoming FastAPI request

    Returns:
        bool: True if the request is valid

    Raises:
        HTTPException: If validation fails
    """
    if not config.braintrust_webhook_secret:
        logger.warning("No Braintrust webhook secret configured. Skipping validation.")
        return True

    # Placeholder implementation - update when Braintrust provides specs
    # Common webhook validation patterns:

    # 1. Check for signature header (e.g., X-Braintrust-Signature)
    signature_header = request.headers.get("x-braintrust-signature")
    if not signature_header:
        logger.warning("No signature header found in request")
        # For now, allow requests without signature during development
        return True

    # 2. Validate signature (example implementation)
    try:
        body = await request.body()
        expected_signature = _compute_signature(body, config.braintrust_webhook_secret)

        if not _verify_signature(signature_header, expected_signature):
            logger.error("Invalid webhook signature")
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

        return True

    except Exception as e:
        logger.error(f"Error validating webhook: {e}")
        raise HTTPException(status_code=401, detail="Webhook validation failed")


def _compute_signature(body: bytes, secret: str) -> str:
    """
    Compute HMAC signature for webhook validation.

    This is a placeholder - update based on Braintrust's actual signing method.
    """
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def _verify_signature(received_signature: str, expected_signature: str) -> bool:
    """
    Verify webhook signature using timing-safe comparison.
    """
    # Remove any prefix (e.g., "sha256=")
    if "=" in received_signature:
        received_signature = received_signature.split("=", 1)[1]

    return hmac.compare_digest(received_signature, expected_signature)


# Decorator for easy validation
def require_valid_webhook(func):
    """Decorator to require valid webhook signature."""

    async def wrapper(request: Request, *args, **kwargs):
        await validate_braintrust_webhook(request)
        return await func(request, *args, **kwargs)

    return wrapper
