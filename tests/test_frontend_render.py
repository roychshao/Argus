"""Task 6/7 headless render/empty-state checks for the Argus dashboard tab.

Boots tests/dev_serve.py (real Task-5 router + product statics), drives
headless Chromium against the SDK-faking harness (tests/harness/) and asserts:
  * pipeline stage names + glyphs + kind tags reach the DOM (brief Step 2),
  * the drawer renders for a deep-linked stage (?drawer=<name>),
  * an unknown ?run= id says 'unknown session' in header and detail,
  * screenshots at 420px are pixel-sane (PIL stddev, non-blank) — written to
    tmp_path so a rerun never dirties tracked evidence PNGs (Task 7 polish),
  * a home with zero runs shows the friendly empty line and no uncaught JS
    errors (brief Step 3),
  * with the registry present but __HERMES_PLUGIN_SDK__ absent, the bundle
    really renders its one-line notice in a live page (Task 7 polish 6a).

Skips (with a loud reason) if chromium is missing or React was never vendored.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHROMIUM = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
REACT = ROOT / "tests" / "harness" / "react.min.js"

pytestmark = pytest.mark.skipif(
    not (CHROMIUM and REACT.is_file()),
    reason="headless check skipped: "
    + ("no chromium binary" if not CHROMIUM else "")
    + (" and" if not CHROMIUM and not REACT.is_file() else "")
    + (" no vendored React (tests/harness/react.min.js) — SDK fidelity lost"
       if not REACT.is_file() else ""),
)


def _build_home(tmp_root, sessions=None):
    """Fixture home via the shared conftest builder (same one tests use)."""
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "tests"))
    import conftest

    if sessions is None:
        sessions = json.loads(
            (ROOT / "fixtures" / "synthetic" / "superpowers_run" / "sessions.json")
            .read_text(encoding="utf-8")
        )
    return conftest.make_home(Path(tmp_root) / "home", sessions=sessions)


class Server:
    def __init__(self, home):
        env = dict(os.environ, HERMES_HOME=str(home))
        self.p = subprocess.Popen(
            [sys.executable, str(ROOT / "tests" / "dev_serve.py")],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
        )
        # Wall-clock-bounded read (Task 7 polish 6b): a dev_serve that boots but
        # never prints the URL must not hang the suite on a blocking read.
        deadline = time.time() + 25
        self.base = None
        buf = b""
        fd = self.p.stdout.fileno()
        try:
            os.set_blocking(fd, False)
        except (OSError, ValueError):
            pass
        while time.time() < deadline and self.base is None:
            try:
                chunk = os.read(fd, 4096)
            except BlockingIOError:
                chunk = b""
            except (OSError, ValueError):
                break
            if chunk:
                buf += chunk
                m = re.search(rb"http://127\.0\.0\.1:\d+", buf)
                if m:
                    self.base = m.group(0).decode()
            elif self.p.poll() is not None:
                break
            else:
                time.sleep(0.05)
        if not self.base:
            err = ""
            self.p.terminate()
            try:
                self.p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.p.kill()
            try:
                err = self.p.stderr.read().decode(errors="replace") or ""
            except (OSError, ValueError):
                err = "(unreadable)"
            raise RuntimeError(f"dev_serve never printed a URL; stderr tail: {err[-800:]}")

    def stop(self):
        self.p.terminate()
        try:
            self.p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.p.kill()

    def url(self, path):
        return self.base + path


def _chromium(args, timeout=90):
    cmd = [CHROMIUM, "--headless=new", "--no-sandbox", "--disable-gpu",
           "--hide-scrollbars"] + args
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r


def _dom(server, query="", budget=8000):
    r = _chromium(["--virtual-time-budget=%d" % budget, "--dump-dom",
                   server.url("/harness/index.html" + query)])
    assert r.returncode == 0, "chromium dump-dom failed: " + r.stderr[-800:]
    return r.stdout


def _pixel_sane(path):
    from PIL import Image, ImageStat

    im = Image.open(path).convert("L")
    st = ImageStat.Stat(im)
    assert im.size[0] >= 300, "screenshot too narrow"
    assert st.stddev[0] > 6, "screenshot looks blank (stddev %.2f)" % st.stddev[0]
    return st.stddev[0]


def _assert_no_page_errors(dom, stderr):
    assert 'data-harness-error="' not in dom, "harness captured an uncaught page error"
    joined = (stderr or "") + dom
    m = re.search(r"Uncaught|ERROR:CONSOLE", joined)
    assert m is None, "console error in run: " + joined[max(0, m.start() - 80):][:300]


def test_pipeline_renders_rows_and_deep_linked_drawer(tmp_path):
    """Brief Step 2: 4-stage run at 420px — rows via dump-dom, drawer open.
    Screenshots land in tmp_path (Task 7 polish 6c): reruns never dirty
    tracked docs/evidence PNGs; the one committed acceptance shot is
    docs/evidence/mvp.png, re-shot manually per README."""
    home = _build_home(tmp_path)
    s = Server(home)
    try:
        # rows land in the DOM
        dom = _dom(s)
        for needle in ("main", "Task 2: build the superpowers adapter",
                       "Task 3: wire the dashboard backend router",
                       "You are a reviewer subagent"):
            assert needle in dom, "stage name missing from DOM: " + needle
        assert dom.count('class="argus-row"') >= 4
        assert "\u2705" in dom                       # done glyph
        assert "plan_task" in dom and "review" in dom  # kind tags
        assert "claude-opus-4-1" in dom              # model when known
        assert "superpowers" in dom                  # teal methodology badge
        assert 'title="Task 2' in dom                # ellipsis rows carry full name
        _assert_no_page_errors(dom, "")

        # deep-linked drawer (?drawer=<stage name>) — same result a tap gives
        stage = "Task 2: build the superpowers adapter semantics layer (detec"
        dom2 = _dom(s, "?drawer=" + urllib.parse.quote(stage, safe=""))
        assert 'class="argus-drawer"' in dom2, "drawer did not render"
        assert "adapter implemented, tests green" in dom2   # final summary
        assert "pure functions only" in dom2                # full goal text
        assert dom2.count('aria-expanded="true"') == 1

        # screenshots: rows + open drawer, and the plain list
        shot = tmp_path / "drawer-420.png"
        r = _chromium(["--virtual-time-budget=8000", "--screenshot=%s" % shot,
                       "--window-size=420,900",
                       s.url("/harness/index.html?drawer=" + urllib.parse.quote(stage, safe=""))])
        assert r.returncode == 0 and shot.is_file(), "screenshot failed: " + r.stderr[-400:]
        print("drawer-420 stddev: %.1f" % _pixel_sane(shot))

        shot2 = tmp_path / "pipeline-420.png"
        r = _chromium(["--virtual-time-budget=8000", "--screenshot=%s" % shot2,
                       "--window-size=420,900", s.url("/harness/index.html")])
        assert r.returncode == 0 and shot2.is_file()
        print("pipeline-420 stddev: %.1f" % _pixel_sane(shot2))
    finally:
        s.stop()


def test_unknown_run_deep_link_says_unknown_session(tmp_path):
    """Task 7 polish 2: an unknown ?run= id must NOT borrow runs[0]'s identity —
    header (picker) and detail both say 'unknown session'."""
    home = _build_home(tmp_path)
    s = Server(home)
    try:
        dom = _dom(s, "?run=definitely-not-a-session")
        assert "unknown session" in dom, "header/detail missing 'unknown session'"
        assert 'unknown session — no run with this id.' in dom
        # and it did not fall back to rendering a real run's stages
        assert 'class="argus-row"' not in dom
        _assert_no_page_errors(dom, "")
    finally:
        s.stop()


def test_empty_state_zero_runs(tmp_path):
    """Brief Step 3: zero runs -> friendly line, no console errors."""
    home = _build_home(tmp_path, sessions=[])  # state.db exists, table empty
    s = Server(home)
    try:
        dom = _dom(s)
        assert "No sessions yet" in dom, "empty-state line missing"
        assert 'class="argus-row"' not in dom
        # --enable-logging=stderr surfaces uncaught JS as CONSOLE errors
        r = subprocess.run(
            [CHROMIUM, "--headless=new", "--no-sandbox", "--disable-gpu",
             "--enable-logging=stderr", "--v=0", "--virtual-time-budget=8000",
             "--dump-dom", s.url("/harness/index.html")],
            capture_output=True, text=True, timeout=90)
        assert r.returncode == 0
        _assert_no_page_errors(r.stdout, r.stderr)
        shot = tmp_path / "empty-420.png"
        _chromium(["--virtual-time-budget=8000", "--screenshot=%s" % shot,
                   "--window-size=420,900", s.url("/harness/index.html")])
        assert shot.is_file()
        _pixel_sane(shot)
    finally:
        s.stop()


def test_sdk_absent_guard_falls_back_to_notice(tmp_path):
    """Plan constraint, REAL check (Task 7 polish 6a): on a page where the
    plugin registry exists but window.__HERMES_PLUGIN_SDK__ does not (old
    dashboard), the bundle registers a one-line-notice component; mounting it
    renders the notice text with zero uncaught page errors."""
    home = _build_home(tmp_path)
    s = Server(home)
    try:
        # Contract guard: the SDK-less branch must stay DOM-free in the bundle
        # itself (renders via returned array, never createElement).
        js = urllib.request.urlopen(s.url("/dashboard-plugins/argus/dist/index.js")).read().decode()
        assert "__HERMES_PLUGIN_SDK__" in js
        assert "needs a newer Hermes dashboard SDK" in js
        # Live eval: registry present, SDK absent.
        r = subprocess.run(
            [CHROMIUM, "--headless=new", "--no-sandbox", "--disable-gpu",
             "--enable-logging=stderr", "--v=0", "--virtual-time-budget=8000",
             "--dump-dom", s.url("/harness/nosdk.html")],
            capture_output=True, text=True, timeout=90)
        assert r.returncode == 0, "chromium nosdk.html failed: " + r.stderr[-400:]
        assert "needs a newer Hermes dashboard SDK to show runs." in r.stdout, \
            "SDK-absent notice not rendered in DOM"
        _assert_no_page_errors(r.stdout, r.stderr)
    finally:
        s.stop()
