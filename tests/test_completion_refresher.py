import threading
import time
from unittest.mock import Mock, patch

import pytest


@pytest.fixture
def refresher():
    from pgcli.completion_refresher import CompletionRefresher

    return CompletionRefresher()


def test_ctor(refresher):
    """
    Refresher object should contain a few handlers
    :param refresher:
    :return:
    """
    assert len(refresher.refreshers) > 0
    actual_handlers = list(refresher.refreshers.keys())
    expected_handlers = [
        "schemata",
        "tables",
        "views",
        "types",
        "databases",
        "casing",
        "functions",
    ]
    assert expected_handlers == actual_handlers


def test_refresh_called_once(refresher):
    """

    :param refresher:
    :return:
    """
    callbacks = Mock()
    pgexecute = Mock(**{"is_virtual_database.return_value": False})
    special = Mock()

    with patch.object(refresher, "_bg_refresh") as bg_refresh:
        actual = refresher.refresh(pgexecute, special, callbacks)
        time.sleep(1)  # Wait for the thread to work.
        assert len(actual) == 1
        assert len(actual[0]) == 4
        assert actual[0][3] == "Auto-completion refresh started in the background."
        bg_refresh.assert_called_with(pgexecute, special, callbacks, None, None)


def test_refresh_called_twice(refresher):
    """
    If refresh is called a second time, it should be restarted
    :param refresher:
    :return:
    """
    callbacks = Mock()

    pgexecute = Mock(**{"is_virtual_database.return_value": False})
    special = Mock()

    def dummy_bg_refresh(*args):
        time.sleep(3)  # seconds

    refresher._bg_refresh = dummy_bg_refresh

    actual1 = refresher.refresh(pgexecute, special, callbacks)
    time.sleep(1)  # Wait for the thread to work.
    assert len(actual1) == 1
    assert len(actual1[0]) == 4
    assert actual1[0][3] == "Auto-completion refresh started in the background."

    actual2 = refresher.refresh(pgexecute, special, callbacks)
    time.sleep(1)  # Wait for the thread to work.
    assert len(actual2) == 1
    assert len(actual2[0]) == 4
    assert actual2[0][3] == "Auto-completion refresh restarted."


def test_refresh_with_callbacks(refresher):
    """
    Callbacks must be called
    :param refresher:
    """
    callbacks = [Mock()]
    pgexecute = Mock(**{"is_virtual_database.return_value": False})
    pgexecute.extra_args = {}
    special = Mock()

    # Set refreshers to 0: we're not testing refresh logic here
    refresher.refreshers = {}
    refresher.refresh(pgexecute, special, callbacks)
    time.sleep(1)  # Wait for the thread to work.
    assert callbacks[0].call_count == 1


def make_executor(dbname):
    """An executor whose copies remember the database at the time of the copy."""
    executor = Mock(dbname=dbname, **{"is_virtual_database.return_value": False})
    executor.copy.side_effect = lambda: Mock(dbname=executor.dbname)
    return executor


def wait_until_idle(refresher):
    deadline = time.time() + 5
    while refresher.is_refreshing() and time.time() < deadline:
        time.sleep(0.01)
    assert not refresher.is_refreshing()


def test_restart_uses_current_database(refresher):
    """
    If the database changes while a refresh is loading, the restarted refresh
    must load the new database into an empty completer
    """
    loading = threading.Event()
    db_changed = threading.Event()
    loaded = []
    executors = []

    def load(completer, executor):
        loaded.append((completer, executor.dbname))
        executors.append(executor)
        loading.set()
        assert db_changed.wait(timeout=5)

    refresher.refreshers = {"load": load}
    executor = make_executor("db1")
    history = Mock(**{"get_strings.return_value": ["select 1"]})
    first, second = Mock(), Mock()

    refresher.refresh(executor, Mock(), first, history=history)
    assert loading.wait(timeout=5)
    executor.dbname = "db2"
    refresher.refresh(executor, Mock(), second)
    db_changed.set()
    wait_until_idle(refresher)

    assert [dbname for _, dbname in loaded] == ["db1", "db2"]
    assert loaded[0][0] is not loaded[1][0]
    for copy in executors:
        copy.conn.close.assert_called_once_with()
    # The interrupted refresh still delivers its result, with the history.
    first.assert_called_once_with(loaded[1][0])
    history.get_strings.assert_called_once_with()
    second.assert_not_called()


def test_refresh_requested_after_loading_is_not_lost(refresher):
    """
    A refresh requested after everything was loaded, but before the thread
    has ended, must still run
    """
    in_callback = threading.Event()
    requested = threading.Event()

    def first(completer):
        in_callback.set()
        assert requested.wait(timeout=5)

    second, third = Mock(), Mock()
    refresher.refreshers = {}
    executor = make_executor("db1")

    refresher.refresh(executor, Mock(), first)
    assert in_callback.wait(timeout=5)
    actual = refresher.refresh(executor, Mock(), second)
    assert actual[0][3] == "Auto-completion refresh restarted."
    requested.set()
    wait_until_idle(refresher)
    second.assert_called_once()

    # Nothing is left over for the next refresh
    actual = refresher.refresh(executor, Mock(), third)
    assert actual[0][3] == "Auto-completion refresh started in the background."
    wait_until_idle(refresher)
    third.assert_called_once()
    second.assert_called_once()
