"""ADELA's automated checks. Run from the repository folder:

python -m unittest discover -s tests -t . -v
"""

import sys
from pathlib import Path

# The application modules live in src/ and import each other by name.
SOURCE = Path(__file__).resolve().parent.parent / 'src'
if str(SOURCE) not in sys.path:
    sys.path.insert(0, str(SOURCE))
