from pgcli.packages.prioritization import PrevalenceCounter


def test_prevalence_counter():
    counter = PrevalenceCounter()
    sql = """SELECT * FROM foo WHERE bar GROUP BY baz;
             select * from foo;
             SELECT * FROM foo WHERE bar GROUP
             BY baz"""
    counter.update(sql)

    keywords = ["SELECT", "FROM", "GROUP BY"]
    expected = [3, 3, 2]
    kw_counts = [counter.keyword_count(x) for x in keywords]
    assert kw_counts == expected
    assert counter.keyword_count("NOSUCHKEYWORD") == 0

    names = ["foo", "bar", "baz"]
    name_counts = [counter.name_count(x) for x in names]
    assert name_counts == [3, 2, 2]


def test_keyword_boundaries_and_overlapping_phrases():
    counter = PrevalenceCounter()
    counter.update_keywords('SeLeCt,select "view" select_id xselect select2 FORCE_NOT_NULL')
    counter.update_keywords("refresh\tMATERIALIZED\nview; materialized  VIEW")

    assert counter.keyword_counts == {
        "SELECT": 2,
        "FORCE_NOT_NULL": 1,
        "REFRESH MATERIALIZED VIEW": 1,
        "MATERIALIZED VIEW": 2,
        "VIEW": 3,
    }


def test_unicode_keyword_matching():
    counter = PrevalenceCounter()
    counter.update_keywords("ſelect İN ın locK acceß éselect selecté GROUP\u00a0BY")

    assert counter.keyword_counts == {"SELECT": 1, "IN": 2, "LOCK": 1, "GROUP BY": 1, "BY": 1}
