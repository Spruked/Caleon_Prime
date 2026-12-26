import subprocess
from pathlib import Path


def test_orb_shows_only_what_is_really_happening():
    done = subprocess.run(["node", str(Path(__file__).with_name("test_orb.js"))],
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
