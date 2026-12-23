package main

import (
	"maps"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"testing"

	"example.com/service/internal/config"
	"go.yaml.in/yaml/v4"
)

func stands() map[string]string {
	return map[string]string{".env.test.local": "docker-compose.test.yml", ".env.dev.local": "docker-compose.dev.yml"}
}

func read(t *testing.T, name string) string {
	t.Helper()
	root, err := projectRoot()
	if err != nil {
		t.Fatal(err)
	}
	text, err := os.ReadFile(filepath.Join(root, name))
	if err != nil {
		t.Fatal(err)
	}
	return string(text)
}

// environment is every variable that the services of a compose file set.
func environment(t *testing.T, file string) map[string]string {
	t.Helper()
	var compose struct {
		Services map[string]struct {
			Environment map[string]string `yaml:"environment"`
		} `yaml:"services"`
	}
	if err := yaml.Unmarshal([]byte(read(t, file)), &compose); err != nil {
		t.Fatal(err)
	}
	all := map[string]string{}
	for _, service := range compose.Services {
		maps.Copy(all, service.Environment)
	}
	return all
}

func TestWhatComposeFixesIsNotInTheLocalFile(t *testing.T) {
	for _, local := range config.LocalFiles() {
		file := stands()[local.Name]
		for _, key := range local.Keys {
			if value, ok := environment(t, file)[key.Name]; ok && !strings.Contains(value, "${"+key.Name) {
				t.Errorf("%s: %s is fixed in environment: and listed for %s", file, key.Name, local.Name)
			}
		}
	}
}

func TestTwoStandsAndNoProdInTheRepository(t *testing.T) {
	root, err := projectRoot()
	if err != nil {
		t.Fatal(err)
	}
	if _, err := os.Stat(filepath.Join(root, "docker-compose.prod.yml")); err == nil {
		t.Error("docker-compose.prod.yml: prod leaves as the kit")
	}
	if regexp.MustCompile(`(?m)^(up-prod|env-test|env-dev|env-prod|env):`).MatchString(read(t, "Makefile")) {
		t.Error("Makefile: a target of a prod stand or of the old env files")
	}
	for _, file := range append(slices.Collect(maps.Values(stands())), "Makefile", localFile) {
		if regexp.MustCompile(`\.env\.prod(\.migrate)?\.local|docker-compose\.prod|env_files\.py|env_file:\s*\.env\.example`).MatchString(read(t, file)) {
			t.Errorf("%s names a prod stand or takes .env.example for real values", file)
		}
	}
}

// makeIn runs a target of the project's Makefile in dir; an empty dir is a new folder with that Makefile alone.
func makeIn(t *testing.T, dir, target string) (in, output string, err error) {
	t.Helper()
	if dir == "" {
		dir = t.TempDir()
		if err := os.WriteFile(filepath.Join(dir, "Makefile"), []byte(read(t, "Makefile")), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	run := exec.CommandContext(t.Context(), "make", target)
	run.Dir = dir
	said, err := run.CombinedOutput()
	return dir, string(said), err
}

func TestMakeCreatesAnEmptyPrivateLocalFileForTestsAndKeepsOne(t *testing.T) {
	dir, said, err := makeIn(t, "", ".env.test.local")
	if err != nil {
		t.Fatal(err, said)
	}
	file, err := os.Stat(filepath.Join(dir, ".env.test.local"))
	if err != nil || file.Size() != 0 || file.Mode().Perm() != 0o600 {
		t.Error(file, err)
	}
	local, own := filepath.Join(dir, ".env.test.local"), "MAIL_API_TOKEN=synthetic\n"
	if err := os.WriteFile(local, []byte(own), 0o600); err != nil {
		t.Fatal(err)
	}
	_, said, err = makeIn(t, dir, ".env.test.local")
	if now, readErr := os.ReadFile(local); err != nil || readErr != nil || string(now) != own {
		t.Error("an existing file is not kept", said, err, readErr)
	}
}

func TestDevStandWithoutItsLocalFileStopsNamingIt(t *testing.T) {
	dir, said, err := makeIn(t, "", "up-dev")
	if err == nil || !strings.Contains(said, ".env.dev.local") {
		t.Error(err, said)
	}
	if _, err := os.Stat(filepath.Join(dir, ".env.dev.local")); err == nil {
		t.Error("an empty file is made where a person has to write the values")
	}
}
