package proto_test

import (
	"io/fs"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"google.golang.org/protobuf/encoding/protojson"
	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/reflect/protoreflect"
	"google.golang.org/protobuf/reflect/protoregistry"

	_ "github.com/to-be-named-1/to-be-named/internal/gen/tobenamed/agent/v1alpha1"
)

// Every package directory under proto/ may hold an examples/ folder with one <Message>.json file per message,
// in the protobuf JSON encoding. Each example must parse strictly into its message and survive a round trip, and
// every request and response of the package's services must have one.
func TestExamples(t *testing.T) {
	examples := map[protoreflect.FullName]string{}
	err := filepath.WalkDir(".", func(path string, d fs.DirEntry, err error) error {
		if err != nil || d.IsDir() || filepath.Ext(path) != ".json" || filepath.Base(filepath.Dir(path)) != "examples" {
			return err
		}
		pkg := strings.ReplaceAll(filepath.ToSlash(filepath.Dir(filepath.Dir(path))), "/", ".")
		examples[protoreflect.FullName(pkg+"."+strings.TrimSuffix(d.Name(), ".json"))] = path
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	if len(examples) == 0 {
		t.Fatal("no examples found")
	}

	packages := map[protoreflect.FullName]bool{}
	for name, path := range examples {
		packages[name.Parent()] = true
		t.Run(string(name), func(t *testing.T) { checkExample(t, name, path) })
	}

	for pkg := range packages {
		protoregistry.GlobalFiles.RangeFilesByPackage(pkg, func(file protoreflect.FileDescriptor) bool {
			services := file.Services()
			for i := range services.Len() {
				methods := services.Get(i).Methods()
				for j := range methods.Len() {
					for _, message := range []protoreflect.MessageDescriptor{methods.Get(j).Input(), methods.Get(j).Output()} {
						if _, ok := examples[message.FullName()]; !ok {
							t.Errorf("%s has no example", message.FullName())
						}
					}
				}
			}
			return true
		})
	}
}

func checkExample(t *testing.T, name protoreflect.FullName, path string) {
	messageType, err := protoregistry.GlobalTypes.FindMessageByName(name)
	if err != nil {
		t.Fatalf("%s names no message: %v", path, err)
	}
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	message := messageType.New().Interface()
	if err := protojson.Unmarshal(data, message); err != nil {
		t.Fatalf("%s does not parse: %v", path, err)
	}
	encoded, err := protojson.Marshal(message)
	if err != nil {
		t.Fatal(err)
	}
	decoded := messageType.New().Interface()
	if err := protojson.Unmarshal(encoded, decoded); err != nil {
		t.Fatal(err)
	}
	if !proto.Equal(message, decoded) {
		t.Errorf("%s changes in a round trip", path)
	}
}
