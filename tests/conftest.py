import os
import sys

# Run every test from the project folder so relative paths in config.py work.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
