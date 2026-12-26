#!/bin/sh
# Checks the IR schema and its conformance corpus (make ir-check), in the ir-check container.
#
# For every IR version: each schema compiles, every document under valid/ passes and every document
# under invalid/schema/ fails for exactly the causes it states, one on each line that starts with "# Fails: ", as jv
# words them. Documents under invalid/subset/ break the YAML subset, which a JSON Schema
# validator cannot see; the compiler's tests check them. The node-type documents that the Python node files
# under python/valid/ must produce are valid documents too; the readers' tests check the rest of python/.
set -eu

JV_VERSION=v0.7.0
IR=ir

if ! go install "github.com/santhosh-tekuri/jsonschema/cmd/jv@${JV_VERSION}" >/tmp/jv-install.log 2>&1; then
	cat /tmp/jv-install.log
	exit 2
fi

output=$(mktemp)
stated=$(mktemp)
found=$(mktemp)

# Nested causes included, but not the lines that only group others.
causes() {
	sed -n 's/^ *- \(at .*\)$/\1/p' "$1" | grep -vE '(allOf|anyOf|oneOf|validation) failed(, none matched)?$' | sort -u
}

failures=0
for schema_dir in "$IR"/schema/src/shadouf/ir/schema/v*/; do
	version=$(basename "$schema_dir")
	document="$schema_dir/document.schema.json"
	corpus="$IR/conformance/$version"

	for schema in "$schema_dir"*.schema.json; do
		if ! jv -q "$schema" >/dev/null; then
			echo "error: $schema does not compile"
			failures=$((failures + 1))
		fi
	done

	for file in "$corpus"/valid/*.yaml "$corpus"/python/valid/*/expected/*.yaml; do
		[ -e "$file" ] || continue
		if ! jv -q "$document" "$file" >/dev/null; then
			echo "error: $file should be valid"
			jv "$document" "$file" || true
			failures=$((failures + 1))
		fi
	done

	for file in "$corpus"/invalid/schema/*.yaml; do
		[ -e "$file" ] || continue
		status=0
		jv "$document" "$file" >"$output" || status=$?
		if [ "$status" -ne 1 ]; then
			echo "error: $file should fail validation (jv exit status $status)"
			failures=$((failures + 1))
			continue
		fi
		sed -n 's/^# Fails: //p' "$file" | sort -u >"$stated"
		causes "$output" >"$found"
		if ! cmp -s "$stated" "$found"; then
			echo "error: $file does not state exactly why it fails"
			comm -23 "$stated" "$found" | sed 's/^/  stated, but not a cause: # Fails: /'
			comm -13 "$stated" "$found" | sed 's/^/  a cause, but not stated: # Fails: /'
			failures=$((failures + 1))
		fi
	done
done

echo "ir-check: $failures error(s)"
[ "$failures" -eq 0 ]
