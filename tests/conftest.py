"""
pytest configuration.

Adds the project root to ``sys.path`` so that the test modules can import
the BB84 package modules regardless of where pytest is invoked from.
"""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
