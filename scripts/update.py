#!/usr/bin/env python3
"""Refresh the Elite Consulting Audiobook Library from the six flagship Spreaker shows.

The public RSS feeds for these shows currently list every active episode, so a
full rebuild is the reliable way to pick up new titles, moved episodes and
cross-show reuploads. Existing book URLs are preserved when the same episode
IDs are still in the catalog.

Usage (from the repository root):
  python3 scripts/update.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)

from generate import main  # noqa: E402

if __name__ == "__main__":
    main()
