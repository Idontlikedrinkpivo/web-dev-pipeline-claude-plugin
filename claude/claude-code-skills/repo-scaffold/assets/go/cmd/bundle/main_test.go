package main

import (
	"bytes"
	"maps"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"
)

const item = "type: object\nproperties: {title: {type: string}}\n"

// contract lays a contract whose two answers refer to the two addresses, and returns its root file. The folder above it
// stands for the rest of the project.
func contract(t *testing.T, first, second string, more map[string]string) string {
	t.Helper()
	top := t.TempDir()
	files := map[string]string{
		"api/openapi.yaml": `openapi: "3.0.3"
info: {title: t, version: "1"}
paths:
  /a: {$ref: ./paths/a.yaml}
  /b: {$ref: ./paths/b.yaml}
components:
  schemas:
    Item: {$ref: ./components/schemas/Item.yaml}
    Inline: {type: string}
`,
		"api/components/schemas/Item.yaml": item,
		"api/paths/a.yaml":                 answer("a", first),
		"api/paths/b.yaml":                 answer("b", second),
		"secret.yaml":                      "type: string\n",
	}
	maps.Copy(files, more)
	for name, text := range files {
		path := filepath.Join(top, name)
		if err := os.MkdirAll(filepath.Dir(path), 0o750); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(path, []byte(text), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	return filepath.Join(top, "api", "openapi.yaml")
}

func answer(operation, ref string) string {
	return "get:\n  operationId: " + operation + "\n  responses:\n    \"200\":\n      description: read\n" +
		"      content: {application/json: {schema: {$ref: '" + ref + "'}}}\n"
}

func TestContractOfSeveralFilesIsJoined(t *testing.T) {
	for name, second := range map[string]string{
		"the same file twice":            "../components/schemas/Item.yaml",
		"a part written in the root":     "../openapi.yaml#/components/schemas/Inline",
		"a part the root lists":          "../openapi.yaml#/components/schemas/Item",
		"a file of another name, nested": "../components/schemas/orders/Order.yaml",
	} {
		file := contract(t, "../components/schemas/Item.yaml", second, map[string]string{"api/components/schemas/orders/Order.yaml": item})
		var out bytes.Buffer
		if err := run(file, &out); err != nil {
			t.Errorf("%s: %v", name, err)
		} else if strings.Contains(out.String(), ".yaml") || !strings.Contains(out.String(), "#/components/schemas/Item") {
			t.Errorf("%s:\n%s", name, out.String())
		}
	}
}

func TestTwoPartsWithOneNameStopTheJoin(t *testing.T) {
	more := map[string]string{
		"api/components/schemas/orders/Item.yaml": "type: object\nproperties: {total: {type: integer}}\n",
		"api/components/schemas/Inline.yaml":      "type: integer\n",
	}
	for name, c := range map[string]struct{ second, one, other string }{
		"two files in different folders": {"../components/schemas/orders/Item.yaml", "schemas/Item.yaml", "orders/Item.yaml"},
		"a file and a part of the root":  {"../components/schemas/Inline.yaml", "openapi.yaml#/components/schemas/Inline", "schemas/Inline.yaml"},
	} {
		var out bytes.Buffer
		err := run(contract(t, "../components/schemas/Item.yaml", c.second, more), &out)
		if err == nil || !strings.Contains(err.Error(), c.one) || !strings.Contains(err.Error(), c.other) || out.Len() > 0 {
			t.Errorf("%s: %v, %d bytes written", name, err, out.Len())
		}
	}
}

func TestNothingOutsideTheContractsFolderIsRead(t *testing.T) {
	var asked atomic.Int32
	other := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		asked.Add(1)
		if _, err := w.Write([]byte(item)); err != nil {
			t.Error(err)
		}
	}))
	defer other.Close()
	linked := func(file string) {
		if err := os.Symlink(filepath.Join("..", "..", "..", "secret.yaml"), filepath.Join(filepath.Dir(file), "components", "schemas", "Link.yaml")); err != nil {
			t.Fatal(err)
		}
	}
	for name, ref := range map[string]string{
		"out by two dots":  "../../secret.yaml",
		"an absolute path": "/etc/hostname",
		"a link":           "../components/schemas/Link.yaml",
		"the network":      other.URL + "/Item.yaml",
		"a file address":   "file:///etc/hostname",
	} {
		file := contract(t, "../components/schemas/Item.yaml", ref, nil)
		if name == "a link" {
			linked(file)
		}
		var out bytes.Buffer
		if err := run(file, &out); err == nil || out.Len() > 0 {
			t.Errorf("%s: %v\n%s", name, err, out.String())
		}
	}
	if asked.Load() != 0 {
		t.Errorf("the address was asked %d times", asked.Load())
	}
}

func TestJoinedContractIsChecked(t *testing.T) {
	file := contract(t, "../components/schemas/Item.yaml", "../components/schemas/Item.yaml",
		map[string]string{"api/paths/b.yaml": "get:\n  operationId: a\n  responses: {\"200\": {description: read}}\n"})
	var out bytes.Buffer
	if err := run(file, &out); err == nil || out.Len() > 0 {
		t.Errorf("two operations with one operationId: %v\n%s", err, out.String())
	}
}
