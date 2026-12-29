"""The base of every format reader's error, and the guard that keeps a damaged file's raw errors inside it.

``CFormatError`` is a ``ValueError``: a caller that catches it catches every reader's own error (``CRdaError``,
``CRdmReadError``, ``CIsdError`` ...), so a damaged file never needs a tuple of ``struct.error``, ``IndexError`` and
``UnicodeDecodeError``. ``reads_records`` wraps a reader's entry point so what a cut or foreign file raises
comes out as the reader's own error.
"""

from __future__ import annotations

import inspect
import struct
from collections.abc import Callable
from functools import wraps

# what a cut or foreign file raises from a record walk, besides the reader's own error
RAW_ERRORS = (struct.error, IndexError, EOFError, UnicodeDecodeError, ArithmeticError, ValueError)


class CFormatError(ValueError):
    """A file that does not hold together: the base of every format reader's own error."""


def reads_records[**P, R](
    error_class: type[CFormatError], also: tuple[type[BaseException], ...] = ()
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Mark a function that walks a file's records: ``struct.error``, ``IndexError``, ``EOFError``,
    ``UnicodeDecodeError``, arithmetic errors and a plain ``ValueError`` come out as ``error_class``, and so do the
    ``also`` types (a member of another type than expected: ``TypeError``, ``AttributeError``, ``KeyError``)."""
    caught = RAW_ERRORS + also

    def mark(function: Callable[P, R]) -> Callable[P, R]:
        if inspect.isgeneratorfunction(function):

            @wraps(function)
            def guarded_walk(*args: P.args, **kwargs: P.kwargs):
                try:
                    yield from function(*args, **kwargs)
                except CFormatError:
                    raise
                except caught as error:
                    raise error_class(f"{function.__name__}: the file is damaged ({error!r})") from error

            return guarded_walk  # type: ignore[return-value]

        @wraps(function)
        def guarded(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                return function(*args, **kwargs)
            except CFormatError:
                raise
            except caught as error:
                raise error_class(f"{function.__name__}: the file is damaged ({error!r})") from error

        return guarded

    return mark
