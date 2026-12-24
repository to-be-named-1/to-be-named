// Package p leaves gaps of every kind: TestReportsWhatNoTestRuns states what the report says about them.
package p

import "errors"

func Sign(n int) (string, error) {
	if n < 0 {
		return "negative", nil
	}
	if n > 9 { // coverage-ignore: no caller passes it
		return "", errors.New("too large")
	} else if n > 8 {
		return "nearly", nil
	}
	switch n {
	case 0:
		return "zero", nil
	case 1: // coverage-ignore: tested elsewhere
		return "one", nil
	case 2: // coverage-ignore
		return "two", nil
	}
	select {
	case <-make(chan int): // coverage-ignore: nothing is sent
		return "", nil
	default:
	}
	return "positive", nil
}

// Uncalled shows that an exclusion covers the block its line opens, not the condition before the brace.
func Uncalled(b bool) {
	if b { // coverage-ignore: unused
		println()
	}
}
