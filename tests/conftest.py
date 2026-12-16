import os
import sys

# The app runs from src/ and imports its modules flat (e.g. `import utils`); do the same in tests.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import matplotlib

matplotlib.use("Agg")
