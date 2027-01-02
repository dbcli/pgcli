Releasing pgcli
---------------

You have been made the maintainer of `pgcli`? Congratulations!

To release a new version of the package:

1. Set the version number (that should follow SemVer) in
   `changelog.rst` by turning the "Upcoming" section title into
   something like "4.7.0 (2026-09-19)" (i.e. the version number
   followed by the date of the release, most probably today); and add
   a new empty "Upcoming" section.

2. The package version is derived from the Git tag by ``setuptools-scm``. Do
   not update a separate version number in the source.

3. [Create a new GitHub release](https://github.com/dbcli/pgcli/releases/new):

   1. Click on "Select tag", input the new tag name (it should start
      with "v", for example "v4.7.0") and click "Create new tag".

   2. Select target branch: `main`.

   3. Input release title: the version number (without "v"), for example
      "4.7.0".

   4. Use one of the following methods to create release notes:
      
      1. copy the corresponding section from `changelog.rst`, or
      2. click "generate notes", and edit the list of changes to categorize the
         PRs into features, bugfixes, or internal changes. This method has the
         advantage of providing links to PRs. On the other hand, you'd want to
         remove changes that are noisy and not public-facing, such as CI fixes, 
         dependabot bumps, or changelog updates.
      
      Double-check the rendered text. Warning: changelog is in reSTructuredText,
      release notes are in Markdown, the syntax is similar but not exactly compatible.


   5. No binary file to upload, default release label ("Latest"), no
      "discussion for this release".

   6. Click on "Publish release".

   This will trigger a GitHub action that runs all the tests, builds
   the package and uploads it to PyPI.