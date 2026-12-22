#!/bin/sh
# Checks the protobuf contracts (make proto-check), in the proto-check container: buf lint, buf breaking against
# the commit in $BASE, and generation again, failing if internal/gen differs from what proto/ generates.
set -eu

BUF="sh tools/proto/buf.sh"
base=${BASE:-origin/dev}

# The repository is mounted from the host and owned by another user. buf breaking clones /src/.git, which git
# checks separately from /src.
git config --global --add safe.directory /src
git config --global --add safe.directory /src/.git

$BUF lint

if git cat-file -e "${base}:proto" 2>/dev/null; then
	$BUF breaking --against ".git#ref=${base}"
else
	echo "proto-check: ${base} has no proto/, so there is nothing to check breaking changes against"
fi

out=$(mktemp -d)
$BUF generate --output "$out"
if ! diff -r "$out/internal/gen" internal/gen; then
	echo "error: internal/gen is not what proto/ generates; run make proto-gen" >&2
	exit 1
fi
