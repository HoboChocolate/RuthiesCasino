#!/usr/bin/env python3
"""Ruthie's Casino. Run this file to play (works from any folder)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from casino.app import main  # noqa: E402

if __name__ == "__main__":
    main()
