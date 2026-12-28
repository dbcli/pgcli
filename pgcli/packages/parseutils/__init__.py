import sqlparse

sqlparse.engine.grouping.MAX_GROUPING_DEPTH = None
sqlparse.engine.grouping.MAX_GROUPING_TOKENS = None

BASE_KEYWORDS = [
    "drop",
    "shutdown",
    "delete",
    "truncate",
    "alter",
    "unconditional_update",
]
ALL_KEYWORDS = BASE_KEYWORDS + ["update"]


def query_starts_with(formatted_sql, prefixes):
    """Check if the query starts with any item from *prefixes*."""
    prefixes = [prefix.lower() for prefix in prefixes]
    return bool(formatted_sql) and formatted_sql.split()[0] in prefixes


def _significant_tokens(tokens):
    """Drop whitespace and comments from *tokens*."""
    return [
        token
        for token in tokens
        if not token.is_whitespace and not isinstance(token, sqlparse.sql.Comment) and token.ttype not in sqlparse.tokens.Comment
    ]


def _is_unconditional_update(tokens):
    """Check if *tokens* form an UPDATE with no WHERE clause at their level."""
    tokens = _significant_tokens(tokens)
    if not tokens or tokens[0].ttype is not sqlparse.tokens.DML:
        return False
    if tokens[0].value.upper() != "UPDATE":
        return False
    return not any(isinstance(token, sqlparse.sql.Where) for token in tokens)


def _cte_bodies(statement):
    """Yield the token lists of the CTE bodies of a statement starting with WITH."""
    for token in statement.tokens:
        if token.ttype is sqlparse.tokens.DML:
            # The main statement starts here; the CTE list is over.
            return
        if isinstance(token, sqlparse.sql.Parenthesis):
            # "name AS [NOT] MATERIALIZED (...)" leaves the body at the top level.
            yield token.tokens[1:-1]
            continue
        if isinstance(token, (sqlparse.sql.Identifier, sqlparse.sql.IdentifierList)):
            for sub in token.get_sublists():
                if isinstance(sub, sqlparse.sql.Parenthesis):
                    yield sub.tokens[1:-1]
                elif isinstance(sub, sqlparse.sql.Identifier):
                    for inner in sub.get_sublists():
                        if isinstance(inner, sqlparse.sql.Parenthesis):
                            yield inner.tokens[1:-1]


def _main_statement_tokens(statement):
    """Return the top-level tokens of the main statement, skipping a leading WITH clause."""
    first_token = statement.token_first(skip_cm=True)
    if first_token is None or first_token.ttype is not sqlparse.tokens.Keyword.CTE:
        return statement.tokens
    for idx, token in enumerate(statement.tokens):
        if token.ttype is sqlparse.tokens.DML:
            return statement.tokens[idx:]
    return []


def query_is_unconditional_update(query):
    """Check if the query is an UPDATE that contains no top-level WHERE clause.

    Uses sqlparse's parse tree (rather than naive whitespace splitting) so that
    the word "where" appearing inside a string literal, comment, or a nested
    subquery doesn't get mistaken for an actual WHERE clause.

    An UPDATE that follows a WITH clause, or that is the body of one of its
    common table expressions, is checked as well.
    """
    statements = sqlparse.parse(query)
    if not statements:
        return False
    statement = statements[0]

    if _is_unconditional_update(_main_statement_tokens(statement)):
        return True
    return any(_is_unconditional_update(body) for body in _cte_bodies(statement))


def query_dml_keywords(query):
    """Return the lowercased DML keywords of a query that starts with WITH.

    A WITH query can modify data both in its main statement
    (``WITH x AS (...) DELETE FROM t``) and in its common table expressions
    (``WITH d AS (DELETE FROM t RETURNING *) SELECT * FROM d``).
    """
    statements = sqlparse.parse(query)
    if not statements:
        return set()
    statement = statements[0]
    first_token = statement.token_first(skip_cm=True)
    if first_token is None or first_token.ttype is not sqlparse.tokens.Keyword.CTE:
        return set()
    dml_keywords = set()
    for body in (_main_statement_tokens(statement), *_cte_bodies(statement)):
        tokens = _significant_tokens(body)
        if tokens and tokens[0].ttype is sqlparse.tokens.DML:
            dml_keywords.add(tokens[0].value.lower())
    return dml_keywords


def is_destructive(queries, keywords):
    """Returns if any of the queries in *queries* is destructive."""
    for query in sqlparse.split(queries):
        if query:
            formatted_sql = sqlparse.format(query.lower(), strip_comments=True).strip()
            if "unconditional_update" in keywords and query_is_unconditional_update(query):
                return True
            if query_starts_with(formatted_sql, keywords):
                return True
            if query_dml_keywords(query).intersection(keyword.lower() for keyword in keywords):
                return True
    return False


def parse_destructive_warning(warning_level):
    """Converts a deprecated destructive warning option to a list of command keywords."""
    if not warning_level:
        return []

    if not isinstance(warning_level, list):
        if "," in warning_level:
            return warning_level.split(",")
        warning_level = [warning_level]

    return {
        "true": ALL_KEYWORDS,
        "false": [],
        "all": ALL_KEYWORDS,
        "moderate": BASE_KEYWORDS,
        "off": [],
        "": [],
    }.get(warning_level[0], warning_level)
