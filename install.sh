#!/usr/bin/env sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DEST="${HOME}/.local/share/intentgit"
BIN="${HOME}/.local/bin"
mkdir -p "$DEST" "$BIN"
rm -rf "$DEST/intentgit"
cp -R "$ROOT/src/intentgit" "$DEST/intentgit"
cat > "$BIN/intent" <<WRAPPER
#!/usr/bin/env sh
PYTHONPATH="$DEST" exec python3 -m intentgit.cli "\$@"
WRAPPER
chmod +x "$BIN/intent"
printf '%s\n' "Installed intent to $BIN/intent"
printf '%s\n' "Ensure $BIN is on PATH."
