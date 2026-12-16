"""UTF-8 bridge for a dedicated agent-browser + Microsoft Edge session."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def session_args(parser):
    parser.add_argument("--session", required=True)
    parser.add_argument("--edge-profile", type=Path, required=True)


def run(args, *command):
    if not args.edge_profile.is_absolute():
        raise ValueError("Use an absolute path to a dedicated Edge profile")
    browser = shutil.which(os.environ.get("AGENT_BROWSER_BIN", "agent-browser"))
    if not browser or Path(browser).suffix.lower() in {".cmd", ".bat", ".ps1"}:
        raise FileNotFoundError("Set AGENT_BROWSER_BIN to the native agent-browser executable")
    for key in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        if key in os.environ:
            edge = Path(os.environ[key]) / "Microsoft/Edge/Application/msedge.exe"
            if edge.is_file():
                break
    else:
        raise FileNotFoundError("Microsoft Edge not found")
    result = subprocess.run(
        [browser, "--session", args.session, "--json", "--headed", "--executable-path",
         str(edge), "--profile", str(args.edge_profile), *command],
        text=True, encoding="utf-8", capture_output=True, timeout=55,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if not result.stdout:
        raise RuntimeError(result.stderr.strip() or f"CLI exited {result.returncode} without JSON")
    response = json.loads(result.stdout)
    if not response["success"]:
        raise RuntimeError(response["error"])
    result.check_returncode()
    return response["data"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    session_args(parser)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.command[:1] != ["--"] or len(args.command) < 2:
        parser.error("provide a command after --")
    print(json.dumps(run(args, *args.command[1:]), ensure_ascii=False))
