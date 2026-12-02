"""Shared test helpers: locate scripts, write temp files, run a script as a subprocess."""
import os
import subprocess
import sys
import tempfile

SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts"))
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)


def write(directory, name, text):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def tmpdir(testcase):
    d = tempfile.TemporaryDirectory()
    testcase.addCleanup(d.cleanup)
    return d.name


def run_cli(script, *args):
    """Run scripts/<script> in isolated mode; return (exit_code, stdout, stderr)."""
    p = subprocess.run([sys.executable, "-B", "-I", os.path.join(SCRIPTS, script), *args],
                       capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr
