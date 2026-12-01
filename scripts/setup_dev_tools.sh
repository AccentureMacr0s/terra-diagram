#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tools="$root/.dev-tools"

if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 ]]; then
  echo "This installer supports Linux x86_64 only; see README for manual prerequisites." >&2
  exit 1
fi
for command in python3 curl sha256sum tar dpkg-deb terraform; do
  if ! command -v "$command" >/dev/null; then
    echo "Missing required command: $command" >&2
    exit 1
  fi
done
if [[ -z "${DISPLAY:-}" ]] && ! command -v xvfb-run >/dev/null; then
  echo "Install xvfb (including xvfb-run and xauth) for headless diagram export." >&2
  exit 1
fi

mkdir -p "$tools/bin"
python3 -m venv "$tools/venv"
"$tools/venv/bin/python" -m pip install -r "$root/requirements-dev.txt"

docs_archive="$tools/terraform-docs-v0.19.0-linux-amd64.tar.gz"
drawio_deb="$tools/drawio-amd64-32.7.4.deb"
curl -fsSL --retry 3 -o "$docs_archive" \
  https://github.com/terraform-docs/terraform-docs/releases/download/v0.19.0/terraform-docs-v0.19.0-linux-amd64.tar.gz
echo "dd741a0ece81059a478684b414d95d72b8b74fa58f50ac4036b4e8b56130d64b  $docs_archive" | sha256sum -c
tar -xzf "$docs_archive" -C "$tools/bin" terraform-docs

curl -fsSL --retry 3 -o "$drawio_deb" \
  https://github.com/jgraph/drawio-desktop/releases/download/v32.7.4/drawio-amd64-32.7.4.deb
echo "ffd8c110f1df8cde26a7fbd801212bd8381d257879f424a2191ec4cc491aa50b  $drawio_deb" | sha256sum -c
dpkg-deb -x "$drawio_deb" "$tools/drawio-32.7.4"
rm -f "$docs_archive" "$drawio_deb"

echo "Dependencies installed in $tools."
echo "Activate them as described in README.md, then run pre-commit run -a."
