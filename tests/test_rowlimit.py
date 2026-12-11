import pytest
from unittest.mock import Mock

from pgcli.main import PGCli


# We need this fixtures because we need PGCli object to be created
# after test collection so it has config loaded from temp directory


@pytest.fixture(scope="module")
def default_pgcli_obj():
    return PGCli()


@pytest.fixture(scope="module")
def DEFAULT(default_pgcli_obj):
    return default_pgcli_obj.row_limit


@pytest.fixture(scope="module")
def LIMIT(DEFAULT):
    return DEFAULT + 1000


@pytest.fixture(scope="module")
def over_default(DEFAULT):
    over_default_cursor = Mock()
    over_default_cursor.configure_mock(rowcount=DEFAULT + 10)
    return over_default_cursor


@pytest.fixture(scope="module")
def over_limit(LIMIT):
    over_limit_cursor = Mock()
    over_limit_cursor.configure_mock(rowcount=LIMIT + 10)
    return over_limit_cursor


@pytest.fixture(scope="module")
def low_count():
    low_count_cursor = Mock()
    low_count_cursor.configure_mock(rowcount=1)
    return low_count_cursor


@pytest.mark.parametrize(
    "stmt",
    [
        "SELECT * FROM students LIMIT 1000",
        "SELECT * FROM students LIMIT\n    1000",
        "SELECT * FROM students LIMIT\t1000",
        "SELECT * FROM students limit 1000",
        "SELECT * FROM students LiMiT 1000",
        "WITH subset AS (SELECT * FROM students) SELECT * FROM subset LIMIT 1000",
    ],
)
def test_row_limit_with_LIMIT_clause(LIMIT, over_limit, stmt):
    cli = PGCli(row_limit=LIMIT)

    result = cli._should_limit_output(stmt, over_limit)
    assert result is False

    cli = PGCli(row_limit=0)
    result = cli._should_limit_output(stmt, over_limit)
    assert result is False


@pytest.mark.parametrize(
    "stmt",
    [
        "SELECT 'LIMIT 1000' FROM students",
        "SELECT * FROM students -- LIMIT 1000",
        "SELECT * FROM students /* LIMIT 1000 */",
    ],
)
def test_row_limit_ignores_LIMIT_in_comments_or_strings(LIMIT, over_limit, stmt):
    cli = PGCli(row_limit=LIMIT)

    result = cli._should_limit_output(stmt, over_limit)
    assert result is True


@pytest.mark.parametrize(
    "stmt",
    [
        "SELECT * FROM (SELECT * FROM students LIMIT 1000) AS subset",
        "WITH subset AS (SELECT * FROM students) SELECT * FROM subset",
        "WITH subset AS (SELECT * FROM students LIMIT 1000) SELECT * FROM subset",
        "WITH source AS MATERIALIZED (SELECT * FROM students) SELECT * FROM source",
    ],
)
def test_row_limit_without_outer_LIMIT_clause(LIMIT, over_limit, stmt):
    cli = PGCli(row_limit=LIMIT)

    assert cli._should_limit_output(stmt, over_limit) is True


def test_row_limit_without_LIMIT_clause(LIMIT, over_limit):
    cli = PGCli(row_limit=LIMIT)
    stmt = "SELECT * FROM students"

    result = cli._should_limit_output(stmt, over_limit)
    assert result is True

    cli = PGCli(row_limit=0)
    result = cli._should_limit_output(stmt, over_limit)
    assert result is False


def test_row_limit_on_non_select(over_limit):
    cli = PGCli()
    stmt = "UPDATE students SET name='Boby'"
    result = cli._should_limit_output(stmt, over_limit)
    assert result is False

    cli = PGCli(row_limit=0)
    result = cli._should_limit_output(stmt, over_limit)
    assert result is False


@pytest.mark.parametrize(
    "stmt",
    [
        "WITH subset AS (SELECT id FROM students) INSERT INTO graduates SELECT id FROM subset RETURNING id",
        "WITH subset AS (SELECT id FROM students) UPDATE students SET active = false WHERE id IN (SELECT id FROM subset) RETURNING id",
        "WITH subset AS (SELECT id FROM students) DELETE FROM students WHERE id IN (SELECT id FROM subset) RETURNING id",
    ],
)
def test_row_limit_does_not_truncate_cte_dml_results(LIMIT, over_limit, stmt):
    cli = PGCli(row_limit=LIMIT)

    assert cli._should_limit_output(stmt, over_limit) is False


def test_row_limit_without_statement_or_result(LIMIT, over_limit):
    cli = PGCli(row_limit=LIMIT)

    assert cli._should_limit_output("", over_limit) is False
    assert cli._should_limit_output("SELECT * FROM students", None) is False


def test_row_limit_does_not_apply_to_special_commands(LIMIT):
    cli = PGCli(row_limit=LIMIT)

    assert cli._should_limit_output(r"\?", [("help text",)]) is False
