package main

import (
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"testing"

	"example.com/service/internal/config"
)

func everything(t *testing.T) []config.Variable {
	t.Helper()
	vars, err := config.Variables()
	if err != nil {
		t.Fatal(err)
	}
	return append(vars, config.Frontend()...)
}

func TestCommittedFilesAreTheRender(t *testing.T) {
	root, err := projectRoot()
	if err != nil {
		t.Fatal(err)
	}
	if err := run(root, true); err != nil {
		t.Error(err)
	}
}

func contents(t *testing.T, path string) string {
	t.Helper()
	text, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	return string(text)
}

func TestHandEditNamesThatFileAlone(t *testing.T) {
	root := t.TempDir()
	doc := filepath.Join(root, deployDoc)
	if err := os.MkdirAll(filepath.Dir(doc), 0o750); err != nil {
		t.Fatal(err)
	}
	empty := "до\n<!-- env-doc:backend -->\n<!-- /env-doc:backend -->\nмежду\n<!-- env-doc:frontend -->\n<!-- /env-doc:frontend -->\nпосле\n"
	if err := os.WriteFile(doc, []byte(empty), 0o600); err != nil {
		t.Fatal(err)
	}
	if err := run(root, false); err != nil {
		t.Fatal(err)
	}
	if err := run(root, true); err != nil {
		t.Fatal(err)
	}
	text := contents(t, doc)
	if !strings.HasPrefix(text, "до\n<!-- env-doc:backend —") || !strings.Contains(text, "<!-- /env-doc:backend -->\nмежду\n") {
		t.Errorf("the text around the tables changed: %s", text)
	}
	for _, name := range []string{kitFile, localFile, deployDoc} {
		path := filepath.Join(root, name)
		before := contents(t, path)
		if err := os.WriteFile(path, []byte(strings.Replace(before, "=", "=x", 1)+"|"), 0o600); err != nil {
			t.Fatal(err)
		}
		err := run(root, true)
		if name == deployDoc { // only its tables are rendered
			if err := os.WriteFile(path, []byte(strings.Replace(before, "| Переменная |", "| Имя |", 1)), 0o600); err != nil {
				t.Fatal(err)
			}
			err = run(root, true)
		}
		if err == nil || strings.Count(err.Error(), "differs") != 1 || !strings.Contains(err.Error(), name) {
			t.Errorf("%s: %v", name, err)
		}
		if err := os.WriteFile(path, []byte(before), 0o600); err != nil {
			t.Fatal(err)
		}
	}
}

func TestDeployDocWithoutMarksIsAnError(t *testing.T) {
	if _, err := tables("<!-- env-doc:frontend -->\n<!-- /env-doc:frontend -->", everything(t)); err == nil || !strings.Contains(err.Error(), "env-doc:backend") {
		t.Error(err)
	}
}

func TestMissingFileIsSaidInWords(t *testing.T) {
	err := run(t.TempDir(), true)
	for _, name := range []string{kitFile, localFile} {
		if err == nil || !strings.Contains(err.Error(), "env-doc: "+name+": нет, запустите env:doc") {
			t.Errorf("%s: %v", name, err)
		}
	}
}

func TestEachTableHasExactlyOnePairOfMarks(t *testing.T) {
	vars := []config.Variable{{Name: "A", Block: "backend"}, {Name: "B", Block: config.BlockFrontend}}
	one := "<!-- env-doc:backend -->\n<!-- /env-doc:backend -->\n<!-- env-doc:frontend -->\n<!-- /env-doc:frontend -->\n"
	if _, err := tables(one, vars); err != nil {
		t.Error(err)
	}
	for table, doc := range map[string]string{
		"backend":  one + "<!-- env-doc:backend -->\nстарое\n<!-- /env-doc:backend -->\n",
		"frontend": one + "<!-- /env-doc:frontend -->\n",
	} {
		if _, err := tables(doc, vars); err == nil || !strings.Contains(err.Error(), "env-doc:"+table) {
			t.Errorf("%s: %v", table, err)
		}
	}
}

func TestLayoutOfBothFiles(t *testing.T) {
	vars := everything(t)
	local, err := localExample(vars)
	if err != nil {
		t.Fatal(err)
	}
	name := regexp.MustCompile(`^[A-Z][A-Z0-9_]*=`)
	comment := regexp.MustCompile(`^# (\[required\] )?(\[secret\] )?[^а-яё\[]`)
	for file, text := range map[string]string{kitFile: kit(vars), localFile: local} {
		if strings.Contains(text, "\n\n\n") || !strings.HasSuffix(text, "\n") || strings.HasSuffix(text, "\n\n") {
			t.Errorf("%s: blank lines", file)
		}
		lines := strings.Split(text, "\n")
		for i, line := range lines {
			if name.MatchString(line) && (!comment.MatchString(lines[i-1]) || lines[i-2] != "") {
				t.Errorf("%s: %s", file, line)
			}
		}
	}
	if regexp.MustCompile(`<[^>]+>`).MatchString(local) {
		t.Error("a placeholder in the root .env.example")
	}
}

func TestEveryVariableIsDescribedForPeople(t *testing.T) {
	seen := map[string]bool{}
	for _, v := range everything(t) {
		if seen[v.Name] || v.Purpose == "" || strings.Contains(v.Purpose, "\n") || v.Example == "" || v.Details == "" || strings.Contains(v.Example+v.Details, "|") {
			t.Errorf("%+v", v)
		}
		if v.Secret && v.Prod != "" && !regexp.MustCompile(`<[^>]+>`).MatchString(v.Prod) {
			t.Errorf("%s: a secret has a value in the kit file", v.Name)
		}
		seen[v.Name] = true
	}
	if len(config.Frontend()) > 0 && !slices.ContainsFunc(config.Frontend(), func(v config.Variable) bool {
		return v.Name == "BACKEND_SERVICE" && v.Required && strings.Contains(v.Purpose, "svc.cluster.local")
	}) {
		t.Error("BACKEND_SERVICE is required and its line names the full name in a cluster")
	}
}
