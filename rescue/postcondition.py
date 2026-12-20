"""Deterministic synchronous postcondition verification; no automatic retries."""
from dataclasses import dataclass
from enum import Enum
from functools import wraps
from inspect import signature
from typing import Callable, Mapping, Any


class Status(str, Enum):
    VERIFIED = 'verified'
    FAILED = 'failed'
    UNKNOWN = 'unknown'


@dataclass(frozen=True)
class VerificationResult:
    status: Status
    executed: bool
    reason: str


class VersionConflict(Exception):
    """Raised by a backend when its atomic compare-and-swap rejects a write."""


def verified(*, read: Callable[[Mapping[str, Any]], Any],
             postcondition: Callable[[Any, Mapping[str, Any]], bool],
             version: Callable[[Any], Any] | None = None,
             errors: tuple[type[Exception], ...] = (TimeoutError, ConnectionError)):
    """Verify final state around one write; optionally pass an expected version.

    With `version`, decorated writes must accept keyword `expected_version`.
    The backend MUST atomically compare that value before committing a write.
    No retry, durable idempotency or exactly-once guarantee is provided.
    """
    def decorate(write):
        sig = signature(write)
        if version is not None and 'expected_version' not in sig.parameters:
            raise TypeError('version requires write(expected_version=...)')

        @wraps(write)
        def guarded(*positional, **keywords):
            bound = sig.bind(*positional, **keywords)
            bound.apply_defaults()
            args = dict(bound.arguments)
            if version is not None and keywords.get('expected_version') is not None:
                raise TypeError('expected_version is managed by @verified')
            try:
                before = read(args)
                if postcondition(before, args):
                    return VerificationResult(Status.VERIFIED, False, 'already satisfied')
                expected = version(before) if version is not None else None
            except errors:
                return VerificationResult(Status.UNKNOWN, False, 'precondition read unavailable')
            ambiguous = False
            conflict = False
            try:
                if version is None:
                    write(*positional, **keywords)
                else:
                    write(*positional, **dict(keywords, expected_version=expected))
            except VersionConflict:
                conflict = True
            except errors:
                ambiguous = True
            try:
                satisfied = postcondition(read(args), args)
            except errors:
                return VerificationResult(Status.UNKNOWN, True, 'postcondition read unavailable')
            if conflict:
                return VerificationResult(Status.UNKNOWN, True, 'version conflict; no retry')
            if satisfied:
                return VerificationResult(Status.VERIFIED, True, 'postcondition confirmed')
            if ambiguous:
                return VerificationResult(Status.UNKNOWN, True, 'ambiguous write; no retry')
            return VerificationResult(Status.FAILED, True, 'postcondition not satisfied')

        return guarded
    return decorate
