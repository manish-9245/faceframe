import pytest
from faceframe.sources import classify

def test_drive_links():
    assert classify("https://drive.google.com/drive/folders/1Xxst0BFgVUz4rkNuedwdtCtFx3YK0ai1?usp=sharing") == ("drive", "1Xxst0BFgVUz4rkNuedwdtCtFx3YK0ai1")

def test_local_path(tmp_path):
    assert classify(str(tmp_path))[0] == "local"

def test_garbage_is_rejected_with_a_readable_message():
    with pytest.raises(ValueError, match=r"\w"): classify("/definitely/not/here")

def test_drive_linked_export(tmp_path):
    import json, pytest
    from fastapi import HTTPException
    from faceframe import server
    (tmp_path / "job.json").write_text(json.dumps({"kind": "drive", "source": "x"}))
    (tmp_path / "drive_ids.json").write_text(json.dumps({"a.jpg": "ID1"}))
    idx = {"media": [{"rel": "a.jpg", "type": "image", "people": [1]}, {"rel": "b.jpg", "type": "image", "people": [1]}],
           "people": [{"id": 1, "count": 2}]}
    out = server.drive_linked(tmp_path, idx)
    assert out["linked"] and out["unlinked"] == 1
    assert out["media"][0]["thumb"].startswith("https://drive.google.com/thumbnail?id=ID1")
    assert out["people"][0]["count"] == 1
    (tmp_path / "job.json").write_text(json.dumps({"kind": "local"}))
    with pytest.raises(HTTPException): server.drive_linked(tmp_path, idx)

def test_terminal_escaped_spaces_in_a_pasted_path(tmp_path):
    d = tmp_path / "My Photos"; d.mkdir()
    assert classify(str(d).replace(" ", "\\ "))[0] == "local"
