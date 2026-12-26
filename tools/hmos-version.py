#!/usr/bin/env python3
"""Count HarmonyOS adaptation commits on the release branch's first-parent chain."""

from pathlib import Path
import subprocess
import re


repo = Path(__file__).resolve().parent.parent

def git(*args):
    return subprocess.check_output(['git', *args], cwd=repo, text=True).strip()

stable_tags = [tag for tag in git('tag', '--merged', 'HEAD').splitlines()
               if re.fullmatch(r'\d+\.\d+\.\d+', tag)]
if not stable_tags:
    raise SystemExit('No reachable stable version tag; fetch the release tags first')
base = max(stable_tags, key=lambda tag: tuple(map(int, tag.split('.'))))
ancestry = set(git('rev-list', '--ancestry-path', f'{base}..HEAD').splitlines())
first_parent = git('rev-list', '--first-parent', f'{base}..HEAD').splitlines()
count = sum(commit in ancestry for commit in first_parent)
print(base if count == 0 else f'{base}-dev.{count - 1}')
