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


def verified(*, read: Callable[[Mapping[str, Any]], Any],
             postcondition: Callable[[Any, Mapping[str, Any]], bool],
             errors: tuple[type[Exception], ...] = (TimeoutError, ConnectionError)):
    """Verify the requested final state before and after at most one write.

    `read(args)` obtains authoritative state; `postcondition(state, args)`
    checks the intended final state. `args` maps parameter names to values.
    Only configured transport exceptions are ambiguous; other errors propagate.
    No concurrency or durable exactly-once guarantees are implied.
    """
    def decorate(write):
        sig = signature(write)

        @wraps(write)
        def guarded(*positional, **keywords):
            bound = sig.bind(*positional, **keywords)
            bound.apply_defaults()
            args = dict(bound.arguments)
            try:
                if postcondition(read(args), args):
                    return VerificationResult(Status.VERIFIED, False, 'already satisfied')
            except errors:
                return VerificationResult(Status.UNKNOWN, False, 'precondition read unavailable')

            ambiguous = False
            try:
                write(*positional, **keywords)
            except errors:
                ambiguous = True
            try:
                satisfied = postcondition(read(args), args)
            except errors:
                return VerificationResult(Status.UNKNOWN, True, 'postcondition read unavailable')
            if satisfied:
                return VerificationResult(Status.VERIFIED, True, 'postcondition confirmed')
            if ambiguous:
                return VerificationResult(Status.UNKNOWN, True, 'ambiguous write; no retry')
            return VerificationResult(Status.FAILED, True, 'postcondition not satisfied')

        return guarded
    return decorate
