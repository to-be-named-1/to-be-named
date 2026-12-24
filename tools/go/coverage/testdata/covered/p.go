// Package m is covered, but for one function that an exclusion leaves out.
package m

func One() int { return 1 }

func Two() int { // coverage-ignore: unused
	return 2
}
