"""
Add the project root to sys.path so that all modules
(logic_utils, ai_debugger, rag_context, logger) are importable
when pytest runs from the tests/ directory.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
