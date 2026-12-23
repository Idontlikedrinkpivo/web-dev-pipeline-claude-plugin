// Command envdoc renders from internal/config the three files people read about the variables: deploy/prod.env.example,
// the tables of documentation/deploy/deploy.md and the root .env.example. With -check it compares and writes nothing.
package main

import (
	"errors"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"unicode"
	"unicode/utf8"

	"example.com/service/internal/config"
)

const (
	kitFile   = "deploy/prod.env.example"
	deployDoc = "documentation/deploy/deploy.md"
	localFile = ".env.example"
	source    = "internal/config/describe.go"
	command   = "go run ./cmd/envdoc"
)

func main() {
	check := flag.Bool("check", false, "compare, write nothing; exit 1 naming each stale file")
	flag.Parse()
	root, err := projectRoot()
	if err == nil {
		err = run(root, *check)
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

// projectRoot is the folder with documentation/: the module's own, or the one above it when the module is backend/.
func projectRoot() (string, error) {
	dir, err := os.Getwd()
	if err != nil {
		return "", fmt.Errorf("find the project: %w", err)
	}
	for ; dir != filepath.Dir(dir); dir = filepath.Dir(dir) {
		if _, err := os.Stat(filepath.Join(dir, "documentation")); err == nil {
			return dir, nil
		}
	}
	return "", errors.New("env-doc: no documentation/ here or above")
}

func run(root string, check bool) error {
	files, err := render(root)
	if err != nil {
		return err
	}
	var stale []error
	for name, text := range files {
		path := filepath.Join(root, name)
		if !check {
			if err := os.MkdirAll(filepath.Dir(path), 0o750); err != nil {
				return fmt.Errorf("env-doc: %w", err)
			}
			if err := os.WriteFile(path, []byte(text), 0o600); err != nil {
				return fmt.Errorf("env-doc: %w", err)
			}
			continue
		}
		switch now, err := os.ReadFile(path); { //nolint:gosec // the three names above
		case errors.Is(err, os.ErrNotExist):
			stale = append(stale, fmt.Errorf("env-doc: %s: нет, запустите env:doc", name)) //nolint:err113 // read by a person
		case err != nil || string(now) != text:
			stale = append(stale, fmt.Errorf("env-doc: %s differs from %s; run %s", name, source, command)) //nolint:err113 // read by a person
		}
	}
	return errors.Join(stale...)
}

func render(root string) (map[string]string, error) {
	vars, err := config.Variables()
	if err != nil {
		return nil, fmt.Errorf("env-doc: %w", err)
	}
	all := append(slices.Clone(vars), config.Frontend()...)
	local, err := localExample(vars)
	if err != nil {
		return nil, err
	}
	files := map[string]string{kitFile: kit(all), localFile: local}
	doc, err := os.ReadFile(filepath.Join(root, deployDoc)) //nolint:gosec // a name of this file
	if errors.Is(err, os.ErrNotExist) {
		return files, nil // the document comes with the release kit
	}
	if err != nil {
		return nil, fmt.Errorf("env-doc: %w", err)
	}
	files[deployDoc], err = tables(string(doc), all)
	return files, err
}

func blocks(vars []config.Variable) []string {
	var names []string
	for _, v := range vars {
		if !slices.Contains(names, v.Block) {
			names = append(names, v.Block)
		}
	}
	return names
}

func kit(vars []config.Variable) string {
	var out []string
	for _, block := range blocks(vars) {
		out = append(out, "# ===== "+block+" =====")
		for _, v := range vars {
			if v.Block == block {
				out = append(out, pair(v, v.Prod))
			}
		}
	}
	return strings.Join(out, "\n\n") + "\n"
}

func localExample(vars []config.Variable) (string, error) {
	known := append(slices.Clone(vars), config.Stand()...)
	var out []string
	for _, file := range config.LocalFiles() {
		out = append(out, "# ===== "+file.Name+" =====")
		for _, key := range file.Keys {
			at := slices.IndexFunc(known, func(v config.Variable) bool { return v.Name == key.Name })
			if at < 0 {
				return "", fmt.Errorf("env-doc: %s of %s is described nowhere", key.Name, file.Name) //nolint:err113 // read by a person
			}
			out = append(out, pair(known[at], key.Value))
		}
	}
	return strings.Join(out, "\n\n") + "\n", nil
}

// pair is the line of marks and purpose with NAME=value under it.
func pair(v config.Variable, value string) string {
	marks := ""
	if v.Required {
		marks += "[required] "
	}
	if v.Secret {
		marks += "[secret] "
	}
	return "# " + marks + sentence(v.Purpose) + "\n" + v.Name + "=" + value
}

// sentence starts a purpose with a capital; one that starts with a value or a name in Latin stays as it is.
func sentence(text string) string {
	first, size := utf8.DecodeRuneInString(text)
	if !unicode.Is(unicode.Cyrillic, first) {
		return text
	}
	return string(unicode.ToUpper(first)) + text[size:]
}

func table(vars []config.Variable) string {
	rows := []string{"| Переменная | Обязательна | Секрет | Пример / формат | Что задаёт |", "|---|---|---|---|---|"}
	word := map[bool]string{true: "да", false: "нет"}
	for _, v := range vars {
		required := word[v.Required]
		if v.Note != "" {
			required = v.Note
		}
		rows = append(rows, fmt.Sprintf("| %s | %s | %s | %s | %s |", v.Name, required, word[v.Secret], v.Example, v.Details))
	}
	return strings.Join(rows, "\n")
}

// tables puts the two tables between their marks in deploy.md; the text around them is the author's.
func tables(doc string, vars []config.Variable) (string, error) {
	byTable := map[string][]config.Variable{}
	for _, v := range vars {
		name := "backend"
		if v.Block == config.BlockFrontend {
			name = "frontend"
		}
		byTable[name] = append(byTable[name], v)
	}
	for name, own := range byTable {
		between := regexp.MustCompile(`(?s)<!-- env-doc:` + name + `\b[^>]*-->.*?<!-- /env-doc:` + name + ` -->`)
		opened := len(regexp.MustCompile(`<!-- env-doc:`+name+`\b`).FindAllString(doc, -1))
		closed := strings.Count(doc, "<!-- /env-doc:"+name+" -->")
		if opened != 1 || closed != 1 || !between.MatchString(doc) { // a second pair would keep the old values unseen
			return "", fmt.Errorf("env-doc: %s: таблице env-doc:%s нужна ровно одна пара <!-- env-doc:%s … --> … <!-- /env-doc:%s -->, "+ //nolint:err113 // read by a person
				"а открывающих меток %d, закрывающих %d", deployDoc, name, name, name, opened, closed)
		}
		text := fmt.Sprintf("<!-- env-doc:%s — сгенерировано из %s (%s), руками не править -->\n%s\n<!-- /env-doc:%s -->", name, source, command, table(own), name)
		doc = between.ReplaceAllLiteralString(doc, text)
	}
	return doc, nil
}
