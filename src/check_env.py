import sys

if sys.version_info < (3, 11):
    sys.exit(f"Need Python 3.11+, now use {sys.version.split()[0]}")

import numpy
import matplotlib

print("Python    :", sys.version.split()[0])
print("NumPy     :", numpy.__version__)
print("Matplotlib:", matplotlib.__version__)
print("Environment is ready!")
