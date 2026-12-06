"""Where faceframe keeps its data. Override with FACEFRAME_HOME."""
import os
from pathlib import Path

HOME = Path(os.environ.get("FACEFRAME_HOME", Path.home() / ".faceframe")).expanduser()
