import importlib
import sys

if sys.version_info < (3, 11):
    sys.exit(f"Need Python 3.11+, currently using {sys.version.split()[0]}")

missing = []
versions = {}
for pkg, import_name in (("numpy", "numpy"), ("matplotlib", "matplotlib.pyplot")):
    try:
        mod = importlib.import_module(import_name)
        root_mod = importlib.import_module(pkg)
        versions[pkg] = getattr(root_mod, "__version__", "unknown")
    except ModuleNotFoundError:
        missing.append(pkg)

if missing:
    sys.exit(
        f"Missing required packages: {', '.join(missing)}.\n"
        f"Install with: pip install {' '.join(missing)}"
    )

print("Python    :", sys.version.split()[0])
print("NumPy     :", versions["numpy"])
print("Matplotlib:", versions["matplotlib"])
print("Environment is ready!")