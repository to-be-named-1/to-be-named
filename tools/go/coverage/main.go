// Command coverage fails when tests leave hand-written Go code uncovered. It reads the profile that
// `go test -coverprofile=cover.out ./...` writes, and runs from the root of the module.
//
// Files that carry Go's marker for generated code are left out. Code that no test can reach is left out by a comment
// on the line that opens its block, which states the reason:
//
//	if err != nil { // coverage-ignore: the directory is a constant
package main

import (
	"cmp"
	"errors"
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"io"
	"os"
	"path/filepath"
	"slices"
	"strings"
)

const marker = "coverage-ignore"

func main() { // coverage-ignore: only calls run, which is tested
	os.Exit(run(".", os.Args[1:], os.Stdout))
}

// run checks the profile named by the only argument against the module at root, writes the report and returns the
// exit status: 0 when every statement is covered, 1 when one is not and 2 when the check itself cannot run.
func run(root string, args []string, out io.Writer) int {
	if len(args) != 1 {
		_, _ = fmt.Fprintln(out, "usage: coverage <profile>")
		return 2
	}
	report, err := check(root, args[0])
	if err != nil {
		_, _ = fmt.Fprintln(out, err)
		return 2
	}
	for _, p := range report.problems {
		_, _ = fmt.Fprintf(out, "%s:%d: %s\n", p.file, p.line, p.text)
	}
	_, _ = fmt.Fprintf(out, "%d of %d statements covered\n", report.covered, report.total)
	if len(report.problems) > 0 {
		return 1
	}
	return 0
}

// report counts the statements of the hand-written code that no exclusion leaves out.
type report struct {
	covered, total int
	problems       []problem
}

type problem struct {
	file string
	line int
	text string
}

// position is a place in a file; lines and columns count from 1, and columns count bytes.
type position struct{ line, column int }

func (p position) before(other position) bool {
	return p.line < other.line || p.line == other.line && p.column < other.column
}

type span struct{ from, to position }

func (s span) holds(other span) bool {
	return !other.from.before(s.from) && !s.to.before(other.to)
}

// block is a run of statements that the profile counts together.
type block struct {
	span
	statements int
	covered    bool
}

func check(root, profile string) (report, error) {
	files, err := readProfile(root, profile)
	if err != nil {
		return report{}, err
	}
	var result report
	for name, blocks := range files {
		source, err := readSource(root, name)
		if err != nil {
			return report{}, err
		}
		if source.generated {
			continue
		}
		result.problems = append(result.problems, source.unexplained...)
		for _, b := range blocks {
			if slices.ContainsFunc(source.excluded, func(s span) bool { return s.holds(b.span) }) {
				continue
			}
			result.total += b.statements
			if b.covered {
				result.covered += b.statements
			} else {
				text := fmt.Sprintf("not covered, to line %d", b.to.line)
				result.problems = append(result.problems, problem{name, b.from.line, text})
			}
		}
	}
	slices.SortFunc(result.problems, func(a, b problem) int {
		return cmp.Or(cmp.Compare(a.file, b.file), cmp.Compare(a.line, b.line))
	})
	return result, nil
}

// readProfile returns the blocks of each file, by its path from the module's root. After a first line that states the
// mode, each line of a profile reads <import path>/<file>:<line>.<column>,<line>.<column> <statements> <count>.
func readProfile(root, path string) (map[string][]block, error) {
	module, err := modulePath(root)
	if err != nil {
		return nil, err
	}
	data, err := os.ReadFile(filepath.Join(root, path))
	if err != nil {
		return nil, err
	}
	files := map[string][]block{}
	for line := range strings.Lines(string(data)) {
		if strings.HasPrefix(line, "mode: ") {
			continue
		}
		name, rest, _ := strings.Cut(line, ":")
		var b block
		var count int
		if _, err := fmt.Sscanf(rest, "%d.%d,%d.%d %d %d",
			&b.from.line, &b.from.column, &b.to.line, &b.to.column, &b.statements, &count); err != nil {
			return nil, fmt.Errorf("%s: %q: %w", path, line, err)
		}
		b.covered = count > 0
		name = strings.TrimPrefix(name, module+"/")
		files[name] = append(files[name], b)
	}
	if len(files) == 0 {
		return nil, fmt.Errorf("%s: the profile holds no statements", path)
	}
	return files, nil
}

func modulePath(root string) (string, error) {
	data, err := os.ReadFile(filepath.Join(root, "go.mod"))
	if err != nil {
		return "", err
	}
	for line := range strings.Lines(string(data)) {
		if module, found := strings.CutPrefix(line, "module "); found {
			return strings.TrimSpace(module), nil
		}
	}
	return "", errors.New("go.mod names no module")
}

type source struct {
	generated   bool
	excluded    []span
	unexplained []problem
}

func readSource(root, name string) (source, error) {
	files := token.NewFileSet()
	file, err := parser.ParseFile(files, filepath.Join(root, name), nil, parser.ParseComments)
	if err != nil {
		return source{}, err
	}
	if ast.IsGenerated(file) {
		return source{generated: true}, nil
	}
	var result source
	marked := map[int]bool{}
	for _, group := range file.Comments {
		for _, comment := range group.List {
			reason, found := strings.CutPrefix(strings.TrimLeft(comment.Text, "/* "), marker)
			if !found {
				continue
			}
			line := files.Position(comment.Pos()).Line
			marked[line] = true
			if strings.Trim(reason, ":*/ ") == "" {
				result.unexplained = append(result.unexplained, problem{name, line, marker + " states no reason"})
			}
		}
	}
	at := func(pos token.Pos) position {
		p := files.Position(pos)
		return position{p.Line, p.Column}
	}
	ast.Inspect(file, func(n ast.Node) bool {
		var s span
		switch n := n.(type) {
		case *ast.BlockStmt:
			s = span{at(n.Lbrace), at(n.End())}
		case *ast.CaseClause:
			s = span{at(n.Colon), at(n.End())}
		case *ast.CommClause:
			s = span{at(n.Colon), at(n.End())}
		default:
			return true
		}
		if marked[s.from.line] {
			result.excluded = append(result.excluded, s)
		}
		return true
	})
	return result, nil
}
