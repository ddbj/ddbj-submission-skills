#!/usr/bin/env bash
# SessionStart hook: install ddbj-submission-tools at the version in TOOLS_VERSION into
# ${CLAUDE_PLUGIN_DATA}/venv-<version>, point ${CLAUDE_PLUGIN_DATA}/current at it, and put the
# package's commands (only those) on PATH through CLAUDE_ENV_FILE. Never fails the session:
# problems are reported on stdout, which Claude reads.
set -u
ROOT=${CLAUDE_PLUGIN_ROOT:?}
DATA=${CLAUDE_PLUGIN_DATA:?}
want=$(tr -d '[:space:]' < "$ROOT/TOOLS_VERSION")
spec=${DDBJ_TOOLS_SPEC:-"git+https://github.com/ddbj/ddbj-submission-tools@$want"}
mkdir -p "$DATA"

# Two sessions starting at once must not install into the same directory together.
# ponytail: no lock where flock is missing (macOS); a clash there only costs a failed install
if command -v flock >/dev/null; then exec 9>"$DATA/.lock" && flock 9; fi

export_path() {
  if [ -e "$DATA/current" ] && [ -n "${CLAUDE_ENV_FILE:-}" ]; then
    echo "export PATH=\"$DATA/bin:\$PATH\"" >> "$CLAUDE_ENV_FILE"
  fi
}

if [ "$(readlink "$DATA/current" 2>/dev/null)" = "venv-$want" ]; then
  export_path
  exit 0
fi

python=""
for p in ${DDBJ_TOOLS_PYTHON:-python3.13 python3.12 python3.11 python3}; do
  if command -v "$p" >/dev/null && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    python=$p
    break
  fi
done
if [ -z "$python" ]; then
  echo "ddbj-submission-tools plugin: Python 3.11 or later was not found, so ddbj-submission-tools $want is not installed. Install it with pip or use the container (see https://github.com/ddbj/ddbj-submission-tools)."
  export_path
  exit 0
fi

venv="$DATA/venv-$want"
rm -rf "$venv"
if "$python" -m venv "$venv" > "$DATA/install.log" 2>&1 \
   && "$venv/bin/python" -m pip install --quiet --disable-pip-version-check "$spec" >> "$DATA/install.log" 2>&1; then
  # Only the package's own commands go on PATH, not the venv's python3 or pip
  mkdir -p "$DATA/bin" && find "$DATA/bin" -type l -delete
  "$venv/bin/python" - "$DATA/bin" <<'PY'
import os, sys
from importlib.metadata import distribution
for ep in distribution("ddbj-submission-tools").entry_points:
    if ep.group == "console_scripts":
        os.symlink(os.path.join("..", "current", "bin", ep.name), os.path.join(sys.argv[1], ep.name))
PY
  # For `ddbj-tools-python -m ddbj_submission_tools...`. A wrapper, not a symlink: python started through a
  # symlink in bin/ does not find the venv. -s: user site-packages must not shadow the package.
  printf '#!/bin/sh\nexec "%s/current/bin/python" -s "$@"\n' "$DATA" > "$DATA/bin/ddbj-tools-python"
  chmod +x "$DATA/bin/ddbj-tools-python"
  ln -sfn "venv-$want" "$DATA/current"
  for old in "$DATA"/venv-*; do
    [ "$old" = "$venv" ] || rm -rf "$old"
  done
  echo "ddbj-submission-tools plugin: installed ddbj-submission-tools $want (commands in $DATA/bin)."
else
  rm -rf "$venv"
  echo "ddbj-submission-tools plugin: installing ddbj-submission-tools $want failed; see $DATA/install.log."
fi
export_path
