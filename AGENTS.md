# Agent instructions

## Project conventions

- pgcli supports Python 3.11 and newer. Keep tool configuration in
  `pyproject.toml`; development dependencies belong in the non-published `dev`
  dependency group.
- Use `uv` for development and dependency management. Follow `CONTRIBUTING.rst`
  for setup, and do not reintroduce `tox.ini`.
- Keep changes focused and consistent with the existing code and test patterns.
  Update the `Upcoming` section of `changelog.rst` for user-visible or
  meaningful internal changes.
- Follow `.github/PULL_REQUEST_TEMPLATE.md` when preparing a pull request.
  Search for related issues and pull requests, and report the exact validation
  commands and results.

## Attribution

- Never add the agent, Copilot, or any AI system as an author or co-author.
- Do not add the agent to `AUTHORS`, set it as commit author, or add a
  `Co-authored-by` trailer for it. Do not otherwise claim agent authorship in
  commits, changelogs, or pull request descriptions.

## Validation

- Unit tests: `uv run tox -e py3.15` (or another supported interpreter).
- Style: `uv run tox -e style`.
- Changelog ReStructuredText: `uv run tox -e rest`.
- Integration tests: `uv run tox -e integration`. These tests connect to
  PostgreSQL and create and drop a database named
  `pgcli_behave_tests_<python-version>`. Confirm the configured server and
  database are safe for test use before running them.
- Packaging: `uv build`.
