import pytest
from faceframe.sources import classify

def test_drive_links():
    assert classify("https://drive.google.com/drive/folders/1Xxst0BFgVUz4rkNuedwdtCtFx3YK0ai1?usp=sharing") == ("drive", "1Xxst0BFgVUz4rkNuedwdtCtFx3YK0ai1")

def test_local_path(tmp_path):
    assert classify(str(tmp_path))[0] == "local"

def test_garbage_is_rejected_with_a_readable_message():
    with pytest.raises(ValueError, match=r"\w"): classify("/definitely/not/here")
