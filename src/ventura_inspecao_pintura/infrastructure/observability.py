"""OpenTelemetry-compatible observability with a no-op default."""

from __future__ import annotations

from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, field
from types import TracebackType
from typing import Any, Protocol


class Span(Protocol):
    def set_attribute(self, key: str, value: str | int | float | bool) -> None: ...

    def record_exception(self, exception: BaseException) -> None: ...


class Tracer(Protocol):
    def start_as_current_span(self, name: str) -> AbstractContextManager[Span]: ...


@dataclass
class NoOpSpan:
    def set_attribute(self, key: str, value: str | int | float | bool) -> None:
        return None

    def record_exception(self, exception: BaseException) -> None:
        return None


@dataclass
class NoOpTracer:
    span: NoOpSpan = field(default_factory=NoOpSpan)

    def start_as_current_span(self, name: str) -> AbstractContextManager[NoOpSpan]:
        return nullcontext(self.span)


@dataclass
class Observability:
    tracer: Tracer = field(default_factory=NoOpTracer)

    def operation(
        self,
        name: str,
        attributes: dict[str, Any] | None = None,
    ) -> AbstractContextManager[Span]:
        manager = self.tracer.start_as_current_span(name)
        if attributes is None:
            return manager
        return _AttributedSpanContext(manager, attributes)


class _AttributedSpanContext(AbstractContextManager[Span]):
    def __init__(self, manager: AbstractContextManager[Span], attributes: dict[str, Any]) -> None:
        self._manager = manager
        self._attributes = attributes
        self._span: Span | None = None

    def __enter__(self) -> Span:
        self._span = self._manager.__enter__()
        for key, value in self._attributes.items():
            if isinstance(value, (str, int, float, bool)):
                self._span.set_attribute(key, value)
        return self._span

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        if exc is not None and self._span is not None:
            self._span.record_exception(exc)
        return self._manager.__exit__(exc_type, exc, traceback)
