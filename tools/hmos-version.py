#!/usr/bin/env python3
"""Keep the stable tag's base version and derive dev.N from Git history."""

from pathlib import Path
import subprocess


repo = Path(__file__).resolve().parent.parent
description = subprocess.check_output(
    ['git', 'describe', '--tags', '--long', '--exclude', '*-dev.*'],
    cwd=repo, text=True).strip()
base, distance, _ = description.rsplit('-', 2)
distance = int(distance)
print(base if distance == 0 else f'{base}-dev.{distance - 1}')
