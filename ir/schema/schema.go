// Package schema holds the IR schema, one JSON Schema 2020-12 document per kind for each IR version (docs/ir).
// The same files are published as the Python package shadouf.ir.schema.
package schema

import (
	"embed"
	"io/fs"
)

// The files live inside the Python package, so that both languages publish the same copy.
//
//go:embed src/shadouf/ir/schema
var files embed.FS

// Schema holds the schema files, at v<version>/<kind>.schema.json.
var Schema = sub(files, "src/shadouf/ir/schema")

func sub(fsys fs.FS, dir string) fs.FS {
	tree, err := fs.Sub(fsys, dir)
	if err != nil { // coverage-ignore: dir is a constant, embedded above
		panic(err)
	}
	return tree
}
