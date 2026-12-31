import os
import signal
import time
from unittest.mock import patch

from utils import dbtest

from pgcli.main import PGCli


def _start_sleep(executor, connection):
    """Send pg_sleep(30) on the executor's connection, and return once it runs.

    A cancel that reaches the backend before it starts the query, while it is
    still reading it, is dropped (ProcessInterrupts in postgres.c), and the
    query then runs to the end. A user's Ctrl-C comes long after, but a test
    cancelling right away could lose that race on a slow CI runner.
    """
    pid = executor.conn.info.backend_pid
    executor.conn.pgconn.send_query(b"select pg_sleep(30)")
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        with connection.cursor() as cur:
            cur.execute("select state, query from pg_stat_activity where pid = %s", (pid,))
            row = cur.fetchone()
        if row and row[0] == "active" and "pg_sleep" in row[1]:
            return
        time.sleep(0.01)
    raise AssertionError("pg_sleep never started on the server")


def _leave_query_unread(executor, connection):
    """Put the connection where a second Ctrl-C leaves it.

    psycopg handles the first Ctrl-C by sending a cancel and then reading the
    server's answer; a second Ctrl-C during that cleanup (easy over an SSH
    tunnel, where it takes a round trip or two) interrupts it, so the query is
    still running on the server and its answer is never read.
    """
    _start_sleep(executor, connection)
    raise KeyboardInterrupt


@dbtest
def test_double_ctrl_c_does_not_leave_the_connection_busy(executor, connection):
    cli = PGCli(pgexecute=executor)
    start = time.monotonic()

    with patch.object(cli, "_evaluate_command", side_effect=lambda text: _leave_query_unread(executor, connection)):
        cli.execute_command("select pg_sleep(30)")
    output, query = cli._evaluate_command("select 40 + 2 as answer")

    # Without the recovery every later statement failed with "another command
    # is already in progress".
    assert query.successful
    assert any("42" in line for line in output)
    # The query was cancelled on the server, not waited out.
    assert time.monotonic() - start < 10


@dbtest
def test_connection_still_busy_after_the_cancel_is_closed_then_reopened(executor, connection):
    cli = PGCli(pgexecute=executor)
    cli.auto_retry_closed_connection = True

    with (
        patch.object(executor, "_drain_results", return_value=False),
        patch.object(cli, "_evaluate_command", side_effect=lambda text: _leave_query_unread(executor, connection)),
    ):
        cli.execute_command("select pg_sleep(30)")
    assert executor.conn.closed

    # The next statement goes through pgcli's usual closed-connection path.
    cli.execute_command("select 1")
    assert not executor.conn.closed
    output, query = cli._evaluate_command("select 40 + 2 as answer")
    assert query.successful


def _send_ctrl_c():
    """Deliver a Ctrl-C to this process, the way a user's keypress would.

    On Windows os.kill(pid, SIGINT) is TerminateProcess(), which takes the
    whole pytest process down, and raising SIGINT while _sigint_ignored()
    holds it at SIG_IGN terminates through the CRT as well. Deliver through
    a no-op handler instead: the signal trips and is swallowed, which is
    what SIG_IGN means here. A console event is closer to a real keypress
    but arrives on another thread at an unpredictable time, and one that
    lands late interrupts the next test.
    """
    if os.name == "nt":
        previous = signal.signal(signal.SIGINT, lambda *_: None)
        try:
            signal.raise_signal(signal.SIGINT)
        finally:
            signal.signal(signal.SIGINT, previous)
    else:
        os.kill(os.getpid(), signal.SIGINT)


def _still_running(connection, pid):
    """Whether backend `pid` is still running its query, given 2s to stop."""
    for _ in range(20):
        with connection.cursor() as cur:
            cur.execute("select state from pg_stat_activity where pid = %s", (pid,))
            row = cur.fetchone()
        if row is None or row[0] != "active":
            return False
        time.sleep(0.1)
    return True


def _leave_query_running_and_closed(executor, connection):
    """Put the connection where psycopg >= 3.3.9 leaves it after a second Ctrl-C.

    psycopg now closes the connection when its cancel is interrupted (psycopg
    #1435), so it is no longer busy but cannot cancel anything either, and the
    server keeps running the query until it next sends the client data.
    """
    _start_sleep(executor, connection)
    executor.conn.pgconn.finish()
    raise KeyboardInterrupt


@dbtest
def test_query_is_cancelled_when_psycopg_closed_the_connection(executor, connection):
    cli = PGCli(pgexecute=executor)
    cli.auto_retry_closed_connection = True
    pid = executor.conn.info.backend_pid

    with patch.object(cli, "_evaluate_command", side_effect=lambda text: _leave_query_running_and_closed(executor, connection)):
        cli.execute_command("select pg_sleep(30)")

    assert not _still_running(connection, pid)
    cli.execute_command("select 1")
    output, query = cli._evaluate_command("select 40 + 2 as answer")
    assert query.successful


@dbtest
def test_saved_cancel_key_is_used_once(executor):
    executor.conn.pgconn.finish()
    assert executor.send_saved_cancel()
    assert not executor.send_saved_cancel()


@dbtest
def test_another_ctrl_c_during_the_recovery_closes_the_connection(executor, connection):
    cli = PGCli(pgexecute=executor)
    pid = executor.conn.info.backend_pid

    with (
        patch.object(executor, "recover_from_interrupt", side_effect=KeyboardInterrupt),
        patch.object(cli, "_evaluate_command", side_effect=lambda text: _leave_query_unread(executor, connection)),
    ):
        cli.execute_command("select pg_sleep(30)")

    assert executor.conn.closed
    # Closing alone would leave the sleep running on the server.
    assert not _still_running(connection, pid)


@dbtest
def test_ctrl_c_during_the_last_resort_cancel_is_ignored(executor, connection):
    # Someone hammering Ctrl-C must not cost the cancel: closing alone would
    # leave the query running on the server.
    pid = executor.conn.info.backend_pid
    _start_sleep(executor, connection)
    name = "cancel_safe" if hasattr(executor.conn, "cancel_safe") else "cancel"
    real_cancel = getattr(executor.conn, name)

    def cancel_with_ctrl_c(*args, **kwargs):
        _send_ctrl_c()
        return real_cancel(*args, **kwargs)

    with patch.object(executor.conn, name, side_effect=cancel_with_ctrl_c):
        executor.abandon_connection()

    assert executor.conn.closed
    assert not _still_running(connection, pid)


@dbtest
def test_idle_connection_is_left_alone(executor):
    # Ctrl-C after the query finished (say, while printing) must not cost the
    # session its settings.
    executor.conn.execute("set application_name = 'kept'")
    conn = executor.conn

    assert executor.recover_from_interrupt() == "idle"
    assert executor.conn is conn
    with executor.conn.cursor() as cur:
        cur.execute("show application_name")
        assert cur.fetchone()[0] == "kept"
