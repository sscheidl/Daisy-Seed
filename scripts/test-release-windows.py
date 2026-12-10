#!/usr/bin/env python3
"""Run the firmware release tests with the Windows Python interpreter."""
import pathlib
import sys
import unittest

root = pathlib.Path(__file__).resolve().parent.parent
suite = unittest.defaultTestLoader.discover(str(root / 'tests'), pattern='test_release_guard.py')
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(not result.wasSuccessful())
