Development Guide
-----------------
This is a guide for developers who would like to contribute to this project.

Before Opening a Pull Request
-----------------------------

Reviews are done by volunteers in their spare time. Please check first:

* Search the open and closed issues and pull requests for the same topic.
* If there is none, open an issue.
* If there is an issue but no pull request, say on the issue that you are
  working on a fix, and link your pull request there when you open it.
* If there is a pull request already, comment on it instead of opening a new
  one. If you still think a separate one is better, open it and link the
  existing one, saying how they differ.

GitHub Workflow
---------------

If you're interested in contributing to pgcli, first of all my heart felt
thanks. `Fork the project <https://github.com/dbcli/pgcli>`_ on github.  Then
clone your fork into your computer (``git clone <url-for-your-fork>``).  Make
the changes and create the commits in your local machine. Then push those
changes to your fork. Then click on the pull request icon on github and create
a new pull request. Add a description about the change and send it along. I
promise to review the pull request in a reasonable window of time and get back
to you.

In order to keep your fork up to date with any changes from mainline, add a new
git remote to your local copy called 'upstream' and point it to the main pgcli
repo.

::

   $ git remote add upstream git@github.com:dbcli/pgcli.git

Once the 'upstream' end point is added you can then periodically do a ``git
pull upstream main`` to update your local copy and then do a ``git push
origin main`` to keep your own fork up to date.

Check Github's `Understanding the GitHub flow guide
<https://guides.github.com/introduction/flow/>`_ for a more detailed
explanation of this process.

Local Setup
-----------

The installation instructions in the README file are intended for users of
pgcli. If you're developing pgcli, you'll need to install it in a slightly
different way so you can see the effects of your changes right away without
having to go through the install cycle every time you change the code.

Set up [uv](https://docs.astral.sh/uv/getting-started/installation/) for development:

::

    cd pgcli
    uv venv
    source .venv/bin/activate

Once the virtualenv is activated, install pgcli using uv as follows:

::

    $ uv pip install --editable .

    or

    $ uv pip install -e .

This will install the necessary dependencies as well as install pgcli from the
working folder into the virtualenv. By installing with ``uv pip install -e .``,
we've linked the pgcli installation with the working copy. Any changes made to
the code are immediately available in the installed version of pgcli. This
makes it easy to change something in the code, launch pgcli and check the
effects of your changes.

Adding PostgreSQL Special (Meta) Commands
-----------------------------------------

If you want to work on adding new meta-commands (such as `\dp`, `\ds`, `dy`),
you need to contribute to `pgspecial <https://github.com/dbcli/pgspecial/>`_
project.

Visual Studio Code Debugging
-----------------------------
To set up Visual Studio Code to debug pgcli requires a launch.json file.

Within the project, create a file: .vscode\\launch.json like below.

::

    {
        // Use IntelliSense to learn about possible attributes.
        // Hover to view descriptions of existing attributes.
        // For more information, visit: https://go.microsoft.com/fwlink/?linkid=830387
        "version": "0.2.0",
        "configurations": [
            {
                "name": "Python: Module",
                "type": "python",
                "request": "launch",
                "module": "pgcli.main",
                "justMyCode": false,
                "console": "externalTerminal",
                "env": {
                    "PGUSER": "postgres",
                    "PGPASS": "password",
                    "PGHOST": "localhost",
                    "PGPORT": "5432"
                }
            }
        ]
    }


Running the integration tests
-----------------------------

Integration tests use `behave package <https://behave.readthedocs.io/>`_ and
pytest.
Configuration settings for this package are provided via a ``behave.ini`` file
in the ``tests`` directory.  An example::

    [behave]
    stderr_capture = false

    [behave.userdata]
    pg_test_user = dbuser
    pg_test_host = db.example.com
    pg_test_port = 30000

First, install the requirements for testing:

::
    $ uv pip install --group dev

Ensure that the database user has permissions to create and drop test databases
by checking your ``pg_hba.conf`` file. The default user should be ``postgres``
at ``localhost``. Make sure the authentication method is set to ``trust``. If
you made any changes to your ``pg_hba.conf`` make sure to restart the postgres
service for the changes to take effect.

::

    # ONLY IF YOU MADE CHANGES TO YOUR pg_hba.conf FILE
    $ sudo service postgresql restart

After that:

::

    $ cd pgcli/tests
    $ behave

These ``behave`` integration tests currently run in CI on Linux only; they do
not work on Windows because of ``pexpect`` incompatibility. Unit tests run on
Linux for every supported Python version and on macOS and Windows for Python
3.11 and 3.15.

To see stdout/stderr, use the following command:

::

    $ behave --no-capture

Troubleshooting the integration tests
-------------------------------------

- Make sure postgres instance on localhost is running
- Check your ``pg_hba.conf`` file to verify local connections are enabled
- Check `this issue <https://github.com/dbcli/pgcli/issues/945>`_ for relevant information.
- `File an issue <https://github.com/dbcli/pgcli/issues/new>`_.

Running the unit tests
----------------------

The unit tests can be run with pytest:

::

    $ cd pgcli
    $ pytest


Coding Style
------------

``pgcli`` uses `ruff <https://github.com/astral-sh/ruff>`_ to format the source code.

Type Checking
-------------

Run the mypy checks with::

    uv run tox -e type

The check covers the production package. Type annotations are being added
incrementally, so unannotated function bodies are not yet checked throughout
the package. Fully annotated modules enforce annotations on all functions.

Releases
--------

If you're the person responsible for releasing `pgcli`, `this guide <https://github.com/dbcli/pgcli/blob/main/RELEASES.md>`_ is for you.
