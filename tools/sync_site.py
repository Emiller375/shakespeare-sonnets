#!/usr/bin/env python3
"""
Publish the Shakespeare Sonnets website to the live site.

What this does, in plain terms:
  Your Website folder is the master copy. This tool does three things, in order:
    1. Saves what changed in the folder -- new files, edited files, and
       anything you deleted.
    2. Downloads any edits made elsewhere (for example by Claude Code working
       in the cloud) into the folder, so the folder stays complete.
    3. Publishes to GitHub, which then refreshes the live site.
  It never forces anything. If your edits and edits made elsewhere touch the
  same lines, it stops, publishes nothing, and leaves your folder as it was.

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


NETWORK_SIGNS = (
    "could not resolve host", "failed to connect",
    "could not connect", "network is unreachable",
    "timed out", "temporary failure in name resolution",
)

AUTH_SIGNS = (
    "authentication failed", "could not read username",
    "could not read password", "permission denied",
    "403", "invalid username or password", "terminal prompts disabled",
)


def stop_for_connection_problem(err, saved_locally):
    """Stop with a plain explanation if err is a network or sign-in failure."""
    low = err.lower()
    saved = (
        "Your changes were saved on this computer, but"
        if saved_locally
        else "Nothing was changed, but"
    )
    if any(s in low for s in NETWORK_SIGNS):
        stop(
            "NO INTERNET CONNECTION",
            f"{saved} the tool couldn't reach GitHub because",
            "there's no internet connection.",
            "",
            "What to do: reconnect to the internet and run this tool again.",
            "Nothing was lost -- it will pick up where it left off next time.",
        )
    if any(s in low for s in AUTH_SIGNS):
        stop(
            "GITHUB SIGN-IN HAS EXPIRED",
            f"{saved} GitHub wouldn't accept the connection",
            "because the sign-in (access token) has expired.",
            "",
            "What to do: bring this to Claude Code to sign in again.",
            "Nothing was lost -- it will publish once you're signed back in.",
        )


def count_commits(range_spec):
    result = git(["rev-list", "--count", range_spec])
    if result.returncode != 0:
        return 0
    return int(result.stdout.strip() or 0)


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

    branch = git(["rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip() or "main"
    remote_ref = f"origin/{branch}"

    # ---- Step 1: save whatever changed in this folder. ----------------------
    status = git(["status", "--porcelain"])
    if status.returncode != 0:
        stop("COULDN'T READ THE FOLDER'S STATUS", status.stderr.strip())

    status_lines = status.stdout.splitlines()
    saved_locally = False
    if status_lines:
        added, changed, removed = classify(status_lines)
        print("  Changes in your folder:")
        print()
        show_list("New files", added)
        show_list("Updated files", changed)
        show_list("Removed files", removed)
        print()

        add = git(["add", "-A"])
        if add.returncode != 0:
            stop("COULDN'T STAGE THE CHANGES", add.stderr.strip())

        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        commit = git(["commit", "-m", f"Update site - {stamp}"])
        if commit.returncode != 0:
            blob = (commit.stdout + commit.stderr).lower()
            if "nothing to commit" not in blob:
                stop("COULDN'T SAVE THE CHANGES",
                     (commit.stdout + commit.stderr).strip())
        else:
            saved_locally = True

    # ---- Step 2: download anything new on the live site. --------------------
    # Edits made elsewhere (for example by Claude Code in the cloud) reach the
    # live site without passing through this folder. Bring them in first, so
    # the folder stays the complete master copy and the publish isn't refused.
    print("  Checking the live site for updates made elsewhere...")
    fetch = git(["fetch", "origin"])
    if fetch.returncode != 0:
        err = fetch.stdout + fetch.stderr
        stop_for_connection_problem(err, saved_locally)
        stop(
            "COULDN'T CHECK THE LIVE SITE FOR UPDATES",
            "Your changes are saved on this computer and nothing was lost.",
            "",
            "What to do: bring this to Claude Code with the message below.",
            "",
            err.strip(),
        )

    remote_exists = git(["rev-parse", "--verify", "--quiet", remote_ref]).returncode == 0

    if remote_exists and count_commits(f"HEAD..{remote_ref}") > 0:
        incoming = git(["diff", "--name-only", f"HEAD...{remote_ref}"])
        files = [f for f in incoming.stdout.splitlines() if f.strip()]

        # Replay this folder's saved changes (if any) on top of the downloaded
        # ones. With no local changes this simply fast-forwards the folder.
        rebase = git(["rebase", remote_ref])
        if rebase.returncode != 0:
            git(["rebase", "--abort"])
            stop(
                "YOUR CHANGES OVERLAP WITH UPDATES MADE ELSEWHERE",
                "The live site has new edits that touch the same lines you",
                "changed in this folder, so the tool can't combine them safely",
                "on its own. Nothing was published and nothing was lost --",
                "your folder is exactly as you left it, with your changes saved.",
                "",
                "What to do: bring this to Claude Code to combine the two.",
            )

        print()
        print("  Downloaded updates into your folder:")
        for f in files:
            print(f"      {f}")
    else:
        print("  No updates from elsewhere -- your folder already has everything.")
    print()

    # ---- Step 3: publish anything the live site doesn't have yet. -----------
    # Counting commits (not just checking the folder) also catches changes
    # saved during an earlier run that couldn't reach GitHub at the time.
    if remote_exists:
        outgoing = count_commits(f"{remote_ref}..HEAD")
    else:
        outgoing = count_commits("HEAD")

    if outgoing == 0:
        print("  Nothing new to publish. The live site matches your folder.")
        pause_and_exit(0)

    to_publish = git(
        ["diff", "--name-status", f"{remote_ref}...HEAD"]
    ) if remote_exists else None

    # Push to GitHub. Try a plain push first; if the branch has no upstream
    # yet, fall back to setting it. Never force -- a rejected push is a signal
    # to stop and ask, not to overwrite the remote.
    push = git(["push"])
    if push.returncode != 0 and "no upstream branch" in push.stderr.lower():
        push = git(["push", "-u", "origin", "HEAD"])

    if push.returncode != 0:
        err = (push.stdout + push.stderr)
        low = err.lower()

        stop_for_connection_problem(err, True)

        if any(s in low for s in (
            "rejected", "non-fast-forward", "fetch first", "behind",
        )):
            stop(
                "THE LIVE SITE CHANGED WHILE PUBLISHING",
                "Someone published to the site in the last few seconds, so",
                "GitHub refused this update. Your changes are saved and safe.",
                "",
                "What to do: just run this tool again -- it will download the",
                "new edits and then publish. If it happens again, bring this",
                "to Claude Code. Do NOT try to force it.",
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
    if to_publish is not None:
        a = c = r = 0
        for row in to_publish.stdout.splitlines():
            code = row[:1]
            if code == "A":
                a += 1
            elif code == "D":
                r += 1
            elif code:
                c += 1
        bits = []
        if a:
            bits.append(f"{a} added")
        if c:
            bits.append(f"{c} updated")
        if r:
            bits.append(f"{r} removed")
        if bits:
            print("  Published: " + ", ".join(bits)
                  + f"  ({a + c + r} file(s) total).")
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
