# tests/conftest.py
import os
import sys

# Make "urlgrab" importable regardless of where pytest is invoked
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
