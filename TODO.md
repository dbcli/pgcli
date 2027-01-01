# Type annotations

Reference: [litecli type-checking PR](https://github.com/dbcli/litecli/pull/233).

## Current state

- Mypy checks the production package, targeting Python 3.11. The `type` tox
  environment runs in CI on Python 3.11.
- `disallow_untyped_defs` is enabled for `pgcli.packages.parseutils` (the
  package's `__init__.py`, not its submodules),
  `pgcli.packages.pgliterals.main`, and `pgcli.packages.prioritization`.
- Most other functions remain unannotated, and mypy does not check the bodies
  of fully unannotated functions by default. Missing imports are ignored and
  there are targeted `type: ignore` comments.
- On the current branch, `.tox/type/bin/python -m mypy --no-incremental`
  passed for 28 source files. Adding `--disallow-untyped-defs` produced 303
  missing-annotation diagnostics.

## Follow-up PR plan

The current PR can proceed as-is. The limits below apply to each follow-up PR:

- Touch at most **5 files** and change at most **500 lines**, counting
  additions and deletions together. Tests, configuration, documentation, and
  this plan all count toward both limits.
- Check the diff against the PR's base before opening it. Split any proposed
  batch further if it would exceed either limit; do not defer necessary fixes
  just to fit the budget.
- Run `uv run tox -e type` and relevant tests for each batch. Preserve intended
  behavior and resolve type errors introduced by the annotations.
- Enable `disallow_untyped_defs` for a module when its final batch is complete.
  Leave room for `pyproject.toml` and any necessary tests in that PR.

Work in roughly this order, with each checkbox representing one PR unless it
needs splitting to meet the limits:

1. Parse utilities:
   - [ ] Annotate `packages/parseutils/utils.py`.
   - [ ] Annotate `packages/parseutils/meta.py`.
   - [ ] Annotate `packages/parseutils/tables.py`.
   - [ ] Annotate `packages/parseutils/ctes.py`.
2. Smaller modules:
   - [ ] Annotate `auth.py` and `config.py`.
   - [ ] Annotate `packages/prompt_utils.py` and
         `packages/formatter/sqlformatter.py`.
   - [ ] Annotate `pgbuffer.py` and `pgtoolbar.py`.
   - [ ] Annotate `pgstyle.py` and `explain_output_formatter.py`.
   - [ ] Annotate `magic.py`.
   - [ ] Annotate `key_bindings.py`.
   - [ ] Annotate `completion_refresher.py`.
   - [ ] Annotate `pyev.py`; split its methods across PRs if necessary.
3. Completion and database execution:
   - [ ] Annotate `packages/sqlcompletion.py` in one or more PRs.
   - [ ] Annotate `pgcompleter.py` in multiple PRs: setup and metadata
         updates, matching and completion, then remaining helpers.
   - [ ] Annotate `pgexecute.py` in multiple PRs: connection and execution,
         then metadata queries and remaining helpers.
4. CLI:
   - [ ] Annotate `main.py` in multiple PRs: setup and commands, connection
         and execution, completion and display, then remaining helpers.
5. Tightening:
   - [ ] Enable `disallow_untyped_defs` package-wide and remove redundant
         per-module overrides.
   - [ ] Review `Any`, missing-import handling, and targeted ignores in
         focused PRs.
   - [ ] Evaluate additional checks from the reference PR, including
         `warn_return_any`, `warn_unreachable`, and `strict_equality`; enable
         them in separate bounded PRs if appropriate.
   - [ ] Update contributor documentation for the final checking policy,
         either alongside a relevant change or in a separate PR.
