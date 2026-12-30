import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

# Saved replies and disputes are in the home folder. The tests delete some, so they get an empty home before CodeTrace is loaded.
HOME = tempfile.TemporaryDirectory(prefix="codetrace-tests-", ignore_cleanup_errors=True)
os.environ["HOME"] = os.environ["USERPROFILE"] = HOME.name
