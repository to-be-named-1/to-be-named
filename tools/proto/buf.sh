#!/bin/sh
# Runs buf at its pinned version. buf is not a Go tool dependency because it requires a pre-release of
# google.golang.org/protobuf, which the generated code would then be built with.
set -eu

BUF_VERSION=v1.76.0

exec go run "github.com/bufbuild/buf/cmd/buf@${BUF_VERSION}" "$@"
