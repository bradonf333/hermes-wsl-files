"""Secret paths stay refused even inside an allowed folder, and symlinks can't escape."""
import os, sys, pathlib, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "dashboard"))
import plugin_api as api
from fastapi import HTTPException

SECRETS = [".ssh/id_rsa", ".gnupg/x", ".env", "auth.json", ".aws/credentials", ".netrc",
           ".bashrc", ".profile", ".zshrc", ".claude/.credentials.json", ".claude.json",
           ".pgpass", ".docker/config.json", ".git-credentials", ".kube/config",
           ".config/gh/hosts.yml", ".hermes/config.yaml", "secrets/db.json"]

@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "_allowed_roots", lambda: [tmp_path.resolve()])
    return tmp_path

@pytest.mark.parametrize("rel", SECRETS)
def test_secret_path_refused(root, rel):
    with pytest.raises(HTTPException) as e:
        api._safe(str(root / rel))
    assert e.value.status_code == 403

def test_normal_file_allowed(root):
    assert api._safe(str(root / "notes.txt")) == (root / "notes.txt").resolve()

def test_symlink_out_of_root_refused(root, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "x.txt"; outside.write_text("s")
    (root / "link.txt").symlink_to(outside)
    with pytest.raises(HTTPException):
        api._safe(str(root / "link.txt"))

def test_listing_hides_secrets(root):
    for n in (".bashrc", ".claude", "secrets", "keep.txt"):
        (root / n).mkdir() if "." not in n or n == ".claude" else (root / n).write_text("x")
    names = {c["name"] for c in __import__("asyncio").run(api.list_dir(str(root)))["entries"]}
    assert names == {"keep.txt"}
