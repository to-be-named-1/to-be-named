package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"

	"github.com/google/go-cmp/cmp"
)

// measure runs the tests of a module under testdata, as make go-check does, and checks the profile. It works on a copy,
// so that no profile is written into the repository.
func measure(t *testing.T, module string) (string, int) {
	t.Helper()
	root := t.TempDir()
	if err := os.CopyFS(root, os.DirFS(filepath.Join("testdata", module))); err != nil {
		t.Fatal(err)
	}
	command := exec.Command("go", "test", "-coverprofile=cover.out", "./...")
	command.Dir = root
	if output, err := command.CombinedOutput(); err != nil {
		t.Fatalf("%v\n%s", err, output)
	}
	var out strings.Builder
	status := run(root, []string{"cover.out"}, &out)
	return out.String(), status
}

func TestReportsWhatNoTestRuns(t *testing.T) {
	t.Parallel()
	out, status := measure(t, "gaps")

	want := `p/p.go:8: not covered, to line 9
p/p.go:13: not covered, to line 14
p/p.go:17: not covered, to line 17
p/p.go:20: coverage-ignore states no reason
p/p.go:33: not covered, to line 33
q/q.go:4: not covered, to line 4
6 of 11 statements covered
`
	if diff := cmp.Diff(strings.Split(want, "\n"), strings.Split(out, "\n")); diff != "" {
		t.Errorf("report (-want +got):\n%s", diff)
	}
	if status != 1 {
		t.Errorf("status = %d, want 1", status)
	}
}

func TestPassesWhenEverythingIsCoveredOrExcluded(t *testing.T) {
	t.Parallel()
	out, status := measure(t, "covered")
	if out != "1 of 1 statements covered\n" || status != 0 {
		t.Errorf("status %d:\n%s", status, out)
	}
}

func TestCannotRun(t *testing.T) {
	for _, tc := range []struct {
		module string
		args   []string
		want   string
	}{
		{"covered", nil, "usage"},
		{"covered", []string{"absent.txt"}, "absent.txt"},
		{"no-go-mod", []string{"profile.txt"}, "go.mod"},
		{"no-module", []string{"profile.txt"}, "names no module"},
		{"empty-profile", []string{"profile.txt"}, "no statements"},
		{"malformed-profile", []string{"profile.txt"}, `"example.com/m/p.go:1\n"`},
		{"no-source", []string{"profile.txt"}, "absent.go"},
	} {
		t.Run(tc.want, func(t *testing.T) {
			var out strings.Builder
			status := run(filepath.Join("testdata", tc.module), tc.args, &out)
			if status != 2 || !strings.Contains(out.String(), tc.want) {
				t.Errorf("status %d, output %q, want 2 and %q", status, out.String(), tc.want)
			}
		})
	}
}
