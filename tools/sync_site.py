#!/usr/bin/env python3
"""
Publish the Shakespeare Sonnets website to the live site.

What this does, in plain terms:
  Your Website folder is the master copy. This tool makes the live site on the
  web an exact mirror of that folder -- new files get added, changed files get
  updated, and anything you deleted from the folder gets removed from the site.
  Nothing here ever edits your files or moves them around. It only copies the
  current state of the folder up to GitHub, which then refreshes the live site.

You never need to touch git. Just double-click SyncSite.bat.

Standard library only -- no packages to install.
"""

import os
import subprocess
import sys
from datetime import datetime

# The website folder is the parent of this script's "tools" folder, so the
# tool works no matter what folder the double-click happens to start from.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.dirname(SCRIPT_DIR)


def git(args):
    """Run a git command inside the website folder and capture its output."""
    return subprocess.run(
        ["git", "-C", SITE_DIR] + args,
        capture_output=True,
        text=True,
    )


def line(char="-"):
    print(char * 64)


def pause_and_exit(code):
    print()
    try:
        input("Press Enter to close this window...")
    except EOFError:
        pass
    sys.exit(code)


def stop(title, *body_lines):
    """Print a clearly-marked failure with a concrete next step, then stop."""
    print()
    line("=")
    print("  " + title)
    line("=")
    for b in body_lines:
        print(b)
    pause_and_exit(1)


def check_git_installed():
    try:
        result = subprocess.run(
            ["git", "--version"], capture_output=True, text=True
        )
    except FileNotFoundError:
        stop(
            "GIT ISN'T INSTALLED",
            "This tool needs Git, and Windows can't find it.",
            "",
            "What to do: install Git from https://git-scm.com/download/win",
            "then double-click this tool again. If it's already installed,",
            "bring this to Claude Code.",
        )
    if result.returncode != 0:
        stop("GIT ISN'T WORKING", result.stderr.strip() or "git --version failed.")


def classify(status_lines):
    """Sort porcelain status lines into added / changed / removed buckets."""
    added, changed, removed = [], [], []
    for raw in status_lines:
        if not raw.strip():
            continue
        code = raw[:2]
        path = raw[3:].strip().strip('"')
        # A rename shows up as a new path plus a deleted old path; reporting it
        # as one add and one remove is accurate enough for a plain summary.
        if "D" in code:
            removed.append(path)
        elif code == "??" or "A" in code:
            added.append(path)
        elif "M" in code or "R" in code or "C" in code:
            changed.append(path)
        else:
            changed.append(path)
    return added, changed, removed


def show_list(label, items):
    if items:
        print(f"  {label}:")
        for it in items:
            print(f"      {it}")


def main():
    print()
    line()
    print("  Publishing your Shakespeare Sonnets website")
    line()
    print(f"  Folder: {SITE_DIR}")
    print()

    check_git_installed()

    # Sanity: is this actually the git working copy of the site?
    top = git(["rev-parse", "--show-toplevel"])
    if top.returncode != 0:
        stop(
            "THIS FOLDER ISN'T SET UP FOR PUBLISHING YET",
            "The Website folder isn't connected to GitHub.",
            "",
            "What to do: bring this to Claude Code -- the one-time setup",
            "hasn't been done, or the .git folder was moved or deleted.",
        )

    # What changed since the last publish?
    status = git(["status", "--porcelain"])
    if status.returncode != 0:
        stop("COULDN'T READ THE FOLDER'S STATUS", status.stderr.strip())

    status_lines = status.stdout.splitlines()
    if not status_lines:
        print("  Nothing has changed since the last time you published.")
        print("  The live site already matches your folder. All good.")
        pause_and_exit(0)

    added, changed, removed = classify(status_lines)

    print("  Here's what will be published:")
    print()
    show_list("New files", added)
    show_list("Updated files", changed)
    show_list("Removed files", removed)
    print()

    # Stage everything (adds, edits, and deletions), then commit.
    add = git(["add", "-A"])
    if add.returncode != 0:
        stop("COULDN'T STAGE THE CHANGES", add.stderr.strip())

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    commit = git(["commit", "-m", f"Update site - {stamp}"])
    if commit.returncode != 0:
        # Nothing to commit is not a real failure; treat it as "up to date".
        blob = (commit.stdout + commit.stderr).lower()
        if "nothing to commit" in blob:
            print("  Nothing new to publish. The live site already matches.")
            pause_and_exit(0)
        stop("COULDN'T SAVE THE CHANGES", (commit.stdout + commit.stderr).strip())

    # Push to GitHub. Try a plain push first; if the branch has no upstream
    # yet, fall back to setting it. Never force -- a rejected push is a signal
    # to stop and ask, not to overwrite the remote.
    push = git(["push"])
    if push.returncode != 0 and "no upstream branch" in push.stderr.lower():
        push = git(["push", "-u", "origin", "HEAD"])

    if push.returncode != 0:
        err = (push.stdout + push.stderr)
        low = err.lower()

        if any(s in low for s in (
            "could not resolve host", "failed to connect",
            "could not connect", "network is unreachable",
            "timed out", "temporary failure in name resolution",
        )):
            stop(
                "NO INTERNET CONNECTION",
                "Your changes were saved on this computer, but they couldn't",
                "reach GitHub because there's no internet connection.",
                "",
                "What to do: reconnect to the internet and run this tool again.",
                "Nothing was lost -- it will publish the saved changes next time.",
            )

        if any(s in low for s in (
            "authentication failed", "could not read username",
            "could not read password", "permission denied",
            "403", "invalid username or password", "terminal prompts disabled",
        )):
            stop(
                "GITHUB SIGN-IN HAS EXPIRED",
                "Your changes were saved on this computer, but GitHub wouldn't",
                "accept them because the sign-in (access token) has expired.",
                "",
                "What to do: bring this to Claude Code to sign in again.",
                "Nothing was lost -- it will publish once you're signed back in.",
            )

        if any(s in low for s in (
            "rejected", "non-fast-forward", "fetch first", "behind",
        )):
            stop(
                "THE LIVE SITE IS AHEAD OF YOUR FOLDER",
                "GitHub refused the update because the site on the web has",
                "changes your folder doesn't. This is unusual -- normally your",
                "folder is the only thing that ever changes the site.",
                "",
                "What to do: bring this to Claude Code. Do NOT try to force it.",
                "Your local changes are saved and safe.",
            )

        stop(
            "COULDN'T PUBLISH TO GITHUB",
            "Your changes were saved on this computer but couldn't be published.",
            "",
            "What to do: bring this to Claude Code with the message below.",
            "",
            err.strip(),
        )

    # Success.
    print()
    line("=")
    print("  DONE -- your changes were published.")
    line("=")
    print()
    total = len(added) + len(changed) + len(removed)
    bits = []
    if added:
        bits.append(f"{len(added)} added")
    if changed:
        bits.append(f"{len(changed)} updated")
    if removed:
        bits.append(f"{len(removed)} removed")
    print("  Published: " + ", ".join(bits) + f"  ({total} file(s) total).")
    print()
    print("  The live site takes a minute or two to catch up. If you just")
    print("  opened it, give it a moment and refresh the page.")
    pause_and_exit(0)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n  Cancelled.")
        pause_and_exit(1)
    except Exception as exc:  # last-resort: never die silently on a double-click
        stop(
            "UNEXPECTED PROBLEM",
            "Something went wrong that this tool didn't expect.",
            "",
            "What to do: bring this to Claude Code with the message below.",
            "",
            f"{type(exc).__name__}: {exc}",
        )
