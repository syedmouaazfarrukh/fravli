import time
from pathlib import Path

try:
    age = time.time() - float(Path('/tmp/fravli-worker-heartbeat').read_text())
except (OSError, ValueError):
    raise SystemExit(1)
raise SystemExit(0 if age < 45 else 1)
