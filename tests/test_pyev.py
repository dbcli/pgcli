import json

import pytest

from pgcli.explain_output_formatter import ExplainOutputFormatter
from pgcli.pyev import Visualizer


def make_node(node_type, plans=(), **kwargs):
    """Build a node with the keys of EXPLAIN (ANALYZE, COSTS, VERBOSE, BUFFERS, FORMAT JSON)."""
    node = {
        "Node Type": node_type,
        "Startup Cost": 0.0,
        "Total Cost": 10.0,
        "Plan Rows": 1,
        "Actual Total Time": 5.0,
        "Actual Rows": 1,
        "Actual Loops": 1,
        "Output": ["id"],
    }
    node.update(kwargs)
    if plans:
        node["Plans"] = list(plans)
    return node


def visualize(plan):
    visualizer = Visualizer(terminal_width=200, color=False)
    visualizer.load({"Plan": plan, "Planning Time": 0.1, "Execution Time": 20.0})
    return visualizer.get_list()


def test_index_condition_is_shown():
    plan = make_node("Index Scan", **{"Index Name": "users_pkey", "Index Cond": "(users.id = 1)"})
    assert "condition (users.id = 1)" in visualize(plan)


def test_hash_condition_is_shown():
    children = [make_node("Seq Scan", **{"Total Cost": 4.0}), make_node("Hash", **{"Total Cost": 4.0})]
    plan = make_node("Hash Join", children, **{"Join Type": "Inner", "Hash Cond": "(o.user_id = u.id)"})
    assert "on (o.user_id = u.id)" in visualize(plan)


def test_cte_scan_is_described():
    output = visualize(make_node("CTE Scan", **{"CTE Name": "recent"}))
    assert "Common Table Expression" in output
    assert "Not found" not in output


def test_cte_time_is_not_subtracted_twice():
    """The 12 ms of the CTE are part of the 13 ms of the CTE Scan."""
    cte = make_node("Seq Scan", **{"Parent Relationship": "InitPlan", "Subplan Name": "CTE recent", "Actual Total Time": 12.0})
    scan = make_node("CTE Scan", **{"CTE Name": "recent", "Actual Total Time": 13.0})
    plan = visualize(make_node("Aggregate", [cte, scan], **{"Total Cost": 30.0, "Actual Total Time": 15.0}))
    assert "Duration: 2.00 ms (10%)" in plan


def test_cte_time_is_subtracted_from_the_scan_it_belongs_to():
    """`WITH recent AS MATERIALIZED (...) SELECT * FROM recent`: the CTE is a child of the only CTE Scan."""
    cte = make_node("Seq Scan", **{"Parent Relationship": "InitPlan", "Subplan Name": "CTE recent", "Actual Total Time": 12.0})
    plan = visualize(make_node("CTE Scan", [cte], **{"CTE Name": "recent", "Actual Total Time": 13.0}))
    assert "Duration: 1.00 ms (5%)" in plan


def test_other_init_plan_time_is_subtracted():
    init_plan = make_node("Seq Scan", **{"Parent Relationship": "InitPlan", "Subplan Name": "InitPlan 1", "Actual Total Time": 12.0})
    plan = visualize(make_node("Result", [init_plan], **{"Actual Total Time": 15.0}))
    assert "Duration: 3.00 ms (15%)" in plan


@pytest.mark.parametrize(
    "plan_rows, actual_rows, expected",
    [
        (10, 5, "Overestimated by 2.00x"),
        (10, 15, "Underestimated by 1.50x"),
        (10, 99, "Underestimated by 9.90x"),
        (10, 100, "Underestimated by 10.00x"),
    ],
)
def test_row_estimate_direction(plan_rows, actual_rows, expected):
    plan = make_node("Seq Scan", **{"Plan Rows": plan_rows, "Actual Rows": actual_rows})
    assert expected in visualize(plan)


def test_exact_row_estimate_is_not_shown():
    assert "estimated" not in visualize(make_node("Seq Scan", **{"Plan Rows": 10, "Actual Rows": 10}))


def test_plan_without_cost():
    """`SELECT * FROM users WHERE false` is planned as a Result node with a cost of 0."""
    plan = make_node(
        "Result", **{"Total Cost": 0.0, "Plan Rows": 0, "Actual Rows": 0, "Actual Total Time": 0.001, "One-Time Filter": "false"}
    )
    data = json.dumps([{"Plan": plan, "Planning Time": 0.1, "Execution Time": 0.02}])
    (output,) = ExplainOutputFormatter(200).format_output([(data,)], ["QUERY PLAN"])
    assert "(0%)" in output
