"""Small, provider-neutral failure taxonomy for application-level retries."""

from __future__ import annotations

from enum import Enum


class ProviderFailureKind(str, Enum):
    RETRYABLE_TRANSIENT = "retryable_transient"
    NON_RETRYABLE_CONFIGURATION = "non_retryable_configuration"
    NON_RETRYABLE_REQUEST = "non_retryable_request"
    AUTHENTICATION = "authentication_failure"
    MODEL_NOT_FOUND = "model_not_found"
    INVALID_REQUEST = "invalid_request"
    RATE_LIMIT = "rate_limit_or_quota"
    CONNECTION = "connection_failure"
    TIMEOUT = "timeout"
    TRANSIENT_UPSTREAM = "transient_upstream"
    INVALID_STRUCTURED_OUTPUT = "invalid_structured_output"
    UNSUPPORTED_MULTIMODAL = "unsupported_multimodal_input"


class ProviderCallError(Exception):
    """A sanitized provider failure with an explicit retry contract."""

    def __init__(
        self,
        message: str,
        *,
        failure_kind: ProviderFailureKind = ProviderFailureKind.NON_RETRYABLE_REQUEST,
    ) -> None:
        super().__init__(message)
        self.failure_kind = failure_kind

    @property
    def retryable(self) -> bool:
        return self.failure_kind in {
            ProviderFailureKind.RETRYABLE_TRANSIENT,
            ProviderFailureKind.RATE_LIMIT,
            ProviderFailureKind.CONNECTION,
            ProviderFailureKind.TIMEOUT,
            ProviderFailureKind.TRANSIENT_UPSTREAM,
        }

    @property
    def terminal_reason(self) -> str:
        if self.retryable:
            return "provider_retry_exhausted"
        if self.failure_kind in {
            ProviderFailureKind.NON_RETRYABLE_CONFIGURATION,
            ProviderFailureKind.AUTHENTICATION,
            ProviderFailureKind.MODEL_NOT_FOUND,
        }:
            return "provider_configuration_error"
        return "provider_request_error"


def _status_code(exc: BaseException) -> int | None:
    status = getattr(exc, "status_code", None)
    if status is None:
        status = getattr(exc, "code", None)
    if status is None:
        status = getattr(getattr(exc, "response", None), "status_code", None)
    return status if isinstance(status, int) else None


def _unwrap(exc: BaseException) -> BaseException:
    """Instructor wraps provider exceptions in InstructorRetryException; classify the original.

    Without this a transient 503/504 or connection error looked like a permanent request error and was never
    retried (found on the Gater runs, 13 Dec 2026).
    """
    seen = 0
    while type(exc).__name__ == "InstructorRetryException" and exc.__cause__ is not None and seen < 5:
        exc = exc.__cause__
        seen += 1
    return exc


def classify_provider_exception(exc: BaseException) -> ProviderFailureKind:
    """Classify using structured exception data, conservatively by default."""
    exc = _unwrap(exc)
    if isinstance(exc, ProviderCallError):
        return exc.failure_kind
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return ProviderFailureKind.RETRYABLE_TRANSIENT

    # OpenAI-compatible and HTTP client SDKs do not consistently inherit
    # from the built-in connection/timeout exceptions. Their exception
    # classes are still structured signals and avoid parsing error text.
    exception_types = {cls.__name__ for cls in type(exc).__mro__}
    if exception_types & {
        "APIConnectionError",
        "APITimeoutError",
        "ConnectError",
        "ConnectTimeout",
        "ReadTimeout",
    }:
        return ProviderFailureKind.RETRYABLE_TRANSIENT

    status = _status_code(exc)
    if status in {408, 409, 429} or (status is not None and status >= 500):
        return ProviderFailureKind.RETRYABLE_TRANSIENT
    if status in {401, 403, 404}:
        return ProviderFailureKind.NON_RETRYABLE_CONFIGURATION
    return ProviderFailureKind.NON_RETRYABLE_REQUEST


def classify_ninerouter_exception(exc: BaseException) -> ProviderFailureKind:
    """Granular classification for 9Router's OpenAI-compatible boundary."""
    exc = _unwrap(exc)
    if isinstance(exc, ProviderCallError):
        return exc.failure_kind
    names = {cls.__name__ for cls in type(exc).__mro__}
    if isinstance(exc, TimeoutError) or names & {"APITimeoutError", "ConnectTimeout", "ReadTimeout"}:
        return ProviderFailureKind.TIMEOUT
    if isinstance(exc, ConnectionError) or names & {"APIConnectionError", "ConnectError"}:
        return ProviderFailureKind.CONNECTION
    status = _status_code(exc)
    if status in {401, 403}:
        return ProviderFailureKind.AUTHENTICATION
    if status == 404:
        return ProviderFailureKind.MODEL_NOT_FOUND
    if status == 429:
        return ProviderFailureKind.RATE_LIMIT
    if status is not None and status >= 500:
        return ProviderFailureKind.TRANSIENT_UPSTREAM
    if status == 415:
        return ProviderFailureKind.UNSUPPORTED_MULTIMODAL
    if status in {400, 409, 422}:
        return ProviderFailureKind.INVALID_REQUEST
    return ProviderFailureKind.NON_RETRYABLE_REQUEST


def combine_failure_kinds(kinds: list[ProviderFailureKind]) -> ProviderFailureKind:
    """A fallback chain is retryable only when every failed path is transient."""
    if kinds and all(kind is ProviderFailureKind.RETRYABLE_TRANSIENT for kind in kinds):
        return ProviderFailureKind.RETRYABLE_TRANSIENT
    if ProviderFailureKind.NON_RETRYABLE_CONFIGURATION in kinds:
        return ProviderFailureKind.NON_RETRYABLE_CONFIGURATION
    return ProviderFailureKind.NON_RETRYABLE_REQUEST


def provider_error_summary(provider: str, exc: BaseException) -> str:
    """Return useful structured context without provider payloads or credentials."""
    if isinstance(exc, ProviderCallError):
        detail = str(exc)
    else:
        status = _status_code(exc)
        detail = type(exc).__name__
        if status is not None:
            detail += f" (status={status})"
    return f"{provider}: {detail}"
