package main

import (
	"errors"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

// A stale render stops the build script before its first call of docker, in either mode: go fails here as env:check does,
// and docker only writes down that it was called.
func TestStaleFilesStopBuildImagesBeforeDocker(t *testing.T) {
	for _, mode := range []string{"candidate", "kit"} {
		dir := t.TempDir()
		for name, text := range map[string]string{
			"scripts/build-images.sh": read(t, "scripts/build-images.sh"),
			"bin/go":                  "#!/bin/sh\necho \"$*\" >>\"$CALLS/go.calls\"\nexit 1\n",
			"bin/docker":              "#!/bin/sh\necho \"$*\" >>\"$CALLS/docker.calls\"\n",
		} {
			path := filepath.Join(dir, name)
			if err := os.MkdirAll(filepath.Dir(path), 0o750); err != nil {
				t.Fatal(err)
			}
			if err := os.WriteFile(path, []byte(text), 0o700); err != nil { // the scripts have to run
				t.Fatal(err)
			}
		}
		if err := os.Mkdir(filepath.Join(dir, "backend"), 0o750); err != nil { // the check may run from there
			t.Fatal(err)
		}
		run := exec.CommandContext(t.Context(), filepath.Join(dir, "scripts", "build-images.sh"), mode)
		run.Dir = dir
		run.Env = append(os.Environ(), "CALLS="+dir, "PATH="+filepath.Join(dir, "bin")+string(os.PathListSeparator)+os.Getenv("PATH"))
		said, err := run.CombinedOutput()
		checked, noCheck := os.ReadFile(filepath.Join(dir, "go.calls"))
		if err == nil || noCheck != nil || !strings.Contains(string(checked), "cmd/envdoc -check") {
			t.Errorf("%s: the build did not stop at env:check: %v %s", mode, err, said)
		}
		if calls, err := os.ReadFile(filepath.Join(dir, "docker.calls")); !errors.Is(err, fs.ErrNotExist) {
			t.Errorf("%s: docker was called before the check: %s", mode, calls)
		}
	}
}
