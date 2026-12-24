"""Review point 2 — secret files are never captured.

The collector reads files from disk at write time to capture their content
(for the artifact diff view). That capture must skip secret/credential
files — the .env family, key/cert stores, SSH private keys, credential
files — so their bytes never enter the SQLite store. The check runs BEFORE
any disk read: a secret path yields no observation at all (honest absence),
while ordinary files are still captured unchanged (the denylist never
over-blocks).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.artifact_capture import ArtifactCapture  # noqa: E402


def _resolver(raw, cd_dir):
    if not isinstance(raw, str) or not raw:
        return None
    if cd_dir and not Path(raw).is_absolute():
        return str(Path(cd_dir) / raw)
    return raw


def _capture():
    return ArtifactCapture(_resolver)


def _write_then_post(tmp_path, rel, content="SECRET=***"):
    cd = str(tmp_path)
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": rel}, cd)  # pre-state: absent
    (tmp_path / rel).write_text(content, encoding="utf-8")  # the tool writes
    return cap.post_tool_call("write_file", {"path": rel}, "evt", cd)  # post


# ---- the secret denylist: no observation, content never stored -------------

def test_env_file_is_not_captured(tmp_path):
    assert _write_then_post(tmp_path, ".env", "API_KEY=***") is None


def test_env_variant_is_not_captured(tmp_path):
    assert _write_then_post(tmp_path, ".env.local", "DB=1") is None


def test_pem_key_is_not_captured(tmp_path):
    assert _write_then_post(tmp_path, "server.pem", "-----BEGIN KEY-----") is None


def test_ssh_private_key_is_not_captured(tmp_path):
    assert _write_then_post(tmp_path, "id_rsa", "-----BEGIN OPENSSH-----") is None


def test_netrc_is_not_captured(tmp_path):
    assert _write_then_post(tmp_path, ".netrc", "machine x login u password p") is None


def test_secret_is_not_captured_even_when_preexisting(tmp_path):
    """A secret file that already existed (modified, not added) is still
    never captured — the gate is the path, not the change type."""
    cd = str(tmp_path)
    (tmp_path / ".env").write_text("OLD=1", encoding="utf-8")
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": ".env"}, cd)
    (tmp_path / ".env").write_text("NEW=2", encoding="utf-8")
    assert cap.post_tool_call("write_file", {"path": ".env"}, "evt", cd) is None


# ---- ordinary files are unaffected (the denylist never over-blocks) --------

def test_ordinary_file_still_captured(tmp_path):
    obs = _write_then_post(tmp_path, "app.py", "print('hi')")
    assert obs is not None
    assert obs["path"] == "app.py"
    assert obs["final"] == "print('hi')"


def test_env_like_but_not_secret_still_captured(tmp_path):
    """A file merely containing 'env' in its name (.environment.yml,
    myenv.py) is NOT a secret — the denylist matches exact secret shapes,
    not substrings."""
    obs = _write_then_post(tmp_path, "environment.yml", "deps: []")
    assert obs is not None
