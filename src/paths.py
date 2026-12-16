"""Where ADELA finds the files that sit beside its code."""

import sys
from pathlib import Path

# In the installed copy, PyInstaller unpacks the assets and the guide beside the modules.
# From source, the modules are in src/ and those files are in the repository folder above it.
ROOT = Path(sys._MEIPASS) if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent.parent
