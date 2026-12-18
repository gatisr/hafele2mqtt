"""_quiet_dbus_pipe, driven by asyncio's own "never retrieved" reporting.

The orphan is made the way dbus-fast 5.2 makes it (checked on the Pi): `_call`
drops the future `send()` returns, and the writer sets the socket error on it.
"""
from __future__ import annotations

import asyncio
import gc

from app.main import _quiet_dbus_pipe


def _reported(make) -> list[dict]:
    """Run `make` on a fresh loop with the handler installed; return what reached the default."""
    loop = asyncio.new_event_loop()
    seen: list[dict] = []
    loop.default_exception_handler = seen.append
    loop.set_exception_handler(_quiet_dbus_pipe)
    try:
        loop.run_until_complete(make(loop))
        gc.collect()                      # the report comes from the future's __del__
    finally:
        loop.close()
    return seen


async def _orphan(loop, exc):
    fut = loop.create_future()
    fut.set_exception(exc)


def test_an_orphaned_dbus_write_with_a_broken_pipe_is_quiet():
    assert _reported(lambda loop: _orphan(loop, BrokenPipeError(32, "Broken pipe"))) == []


def test_any_other_orphaned_exception_is_still_reported():
    seen = _reported(lambda loop: _orphan(loop, ValueError("boom")))
    assert [type(c["exception"]) for c in seen] == [ValueError]


def test_a_task_that_dies_on_a_broken_pipe_is_still_reported():
    async def make(loop):
        async def dies():
            raise BrokenPipeError(32, "Broken pipe")
        loop.create_task(dies())
        await asyncio.sleep(0)

    seen = _reported(make)
    assert [type(c["exception"]) for c in seen] == [BrokenPipeError]
