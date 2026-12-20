"""Small synchronous postcondition guard; no LLM, no implicit retries."""
from dataclasses import dataclass
from enum import Enum
from functools import wraps
from typing import Callable, Generic, TypeVar

T = TypeVar('T')


class Verdict(str, Enum):
    VERIFIED = 'verified'
    FAILED = 'failed'
    UNKNOWN = 'unknown'


@dataclass(frozen=True)
class Check(Generic[T]):
    verdict: Verdict
    executed: bool
    observation: T | None = None
    reason: str = ''


def verify_postcondition(read: Callable[..., T], satisfied: Callable[[T], bool],
                         *, errors: tuple[type[Exception], ...] = (TimeoutError, ConnectionError)):
    """Wrap a state-changing function with authoritative before/after reads.

    `read` receives the wrapped call's arguments. `satisfied` tests target state.
    A satisfied precondition skips the write. A failed read or ambiguous write
    never triggers a retry. Callers must ensure the predicate identifies the
    intended operation and enforce concurrency/idempotency in their backend.
    """
    def decorate(write):
        @wraps(write)
        def guarded(*args, **kwargs):
            try:
                before = read(*args, **kwargs)
                if satisfied(before):
                    return Check(Verdict.VERIFIED, False, before, 'already satisfied')
            except errors:
                return Check(Verdict.UNKNOWN, False, reason='precondition read unavailable')
            write_error = False
            try:
                write(*args, **kwargs)
            except errors:
                write_error = True
            try:
                after = read(*args, **kwargs)
                if satisfied(after):
                    return Check(Verdict.VERIFIED, True, after, 'postcondition confirmed')
            except errors:
                return Check(Verdict.UNKNOWN, True, reason='postcondition read unavailable')
            if write_error:
                return Check(Verdict.UNKNOWN, True, after, 'ambiguous write; no retry')
            return Check(Verdict.FAILED, True, after, 'postcondition not satisfied')
        return guarded
    return decorate
