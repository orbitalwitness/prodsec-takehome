#!/usr/bin/env python3
"""Prints the commits since the last tag. Run by hand before a release."""

from git import Repo

repo = Repo(".")
tags = sorted(repo.tags, key=lambda tag: tag.commit.committed_datetime)
since = f"{tags[-1].name}..HEAD" if tags else "HEAD"
for commit in repo.iter_commits(since):
    print(f"{commit.hexsha[:8]} {commit.summary}")
