# Shakespeare Sonnets on the Web

Essays by Eric Miller — close readings of Shakespeare's sonnets, one at a time.
Each page is a self-contained essay with the sonnet pinned on screen and
highlighted line by line as you read. Texts modernized from the 1609 Quarto.

The site grows toward all 154 sonnets.

## Publishing an update

This folder is the master copy of the site. To push the current state of the
folder to the live web site, double-click:

    tools\SyncSite.bat

It saves what changed in the folder (new, updated and deleted files), first
downloads any edits made elsewhere -- such as changes Claude Code made from the
cloud -- so the folder stays the complete master copy, then publishes and tells
you in plain language what it downloaded and what it published. If your edits
and outside edits touch the same lines, it stops without publishing and nothing
is lost. The live site
refreshes within a minute or two. You never need to run any commands yourself.

## What's in here

- `index.html` — the landing page (featured sonnet, the sequence index, footer)
- `sonnet-N-*.html` — one essay per sonnet
- `glossary.html` — A Close Reader's Glossary
- `.nojekyll` — tells GitHub Pages to serve the files exactly as written
- `tools\` — the one-click publishing tool

## Setup notes

Verified on this machine at setup time:

- Git 2.53.0
- Python 3.14.4

Both are needed by the publishing tool. The tool itself uses only Python's
standard library — there is nothing extra to install.
