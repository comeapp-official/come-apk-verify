#!/usr/bin/env bash
set -euo pipefail

EXPECTED_VERSION="1.14"
EXPECTED_BYTES="3341020"
EXPECTED_SHA256="ab4200ba081f53a1f2db32cf59dc6bc5045626a1b25264283dc8023b4122178c"

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 /path/to/Come.apk" >&2
  exit 2
fi

APK_PATH="$1"
if [[ ! -f "$APK_PATH" ]]; then
  echo "Error: file not found: $APK_PATH" >&2
  exit 2
fi

if command -v sha256sum >/dev/null 2>&1; then
  ACTUAL_SHA256="$(sha256sum "$APK_PATH" | awk '{print $1}')"
elif command -v shasum >/dev/null 2>&1; then
  ACTUAL_SHA256="$(shasum -a 256 "$APK_PATH" | awk '{print $1}')"
else
  echo "Error: neither sha256sum nor shasum is available" >&2
  exit 2
fi

ACTUAL_BYTES="$(wc -c < "$APK_PATH" | tr -d '[:space:]')"

if [[ "$ACTUAL_BYTES" == "$EXPECTED_BYTES" && "$ACTUAL_SHA256" == "$EXPECTED_SHA256" ]]; then
  echo "VERIFIED: matches official Come.apk v${EXPECTED_VERSION} (come.app/app/)"
  echo "  Size:    ${ACTUAL_BYTES} bytes"
  echo "  SHA-256: ${ACTUAL_SHA256}"
  exit 0
fi

echo "FAILED: file does NOT match official Come.apk v${EXPECTED_VERSION}" >&2
echo "  Expected size:    ${EXPECTED_BYTES} bytes (got ${ACTUAL_BYTES})" >&2
echo "  Expected SHA-256: ${EXPECTED_SHA256}" >&2
echo "  Actual SHA-256:   ${ACTUAL_SHA256}" >&2
echo "  Official reference: https://come.app/app/" >&2
exit 1
