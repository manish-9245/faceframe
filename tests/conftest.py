import os, tempfile
# Every test runs against a throwaway home folder, never the real ~/.faceframe.
os.environ.setdefault("FACEFRAME_HOME", tempfile.mkdtemp(prefix="faceframe-test-"))
os.environ.setdefault("FACEFRAME_MODELS", tempfile.mkdtemp(prefix="faceframe-models-"))
