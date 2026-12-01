#!/usr/bin/env python3
"""Export the generated draw.io overview with draw.io Desktop."""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    drawio = os.environ.get("DRAWIO", "drawio")
    if not shutil.which(drawio):
        sys.exit("draw.io Desktop is required; set DRAWIO to its executable.")
    command = [drawio]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        command.append("--no-sandbox")
    command += ["--export", "--scale", "0.5", "--format", "png", "--output",
                os.path.join(ROOT, "docs", "overview.png"),
                os.path.join(ROOT, "docs", "overview.drawio")]
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        if not shutil.which("xvfb-run"):
            sys.exit("xvfb-run is required to export draw.io diagrams without a display.")
        command = ["xvfb-run", "-a"] + command
    subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
