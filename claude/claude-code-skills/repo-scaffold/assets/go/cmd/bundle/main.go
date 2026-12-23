// Command bundle prints the contract of documentation/api as one file: the generator takes the name of a type from
// components, and a reference to a file beside it has none. It reads the files of the contract's folder and nothing
// else, and stops when two files give a part of one kind the same name: one of them would be lost without a word.
package main

import (
	"context"
	"errors"
	"fmt"
	"io"
	"net/url"
	"os"
	"path"
	"path/filepath"
	"strings"

	"github.com/getkin/kin-openapi/openapi3"
	"go.yaml.in/yaml/v4"
)

var (
	errOutside  = errors.New("a $ref leads out of the contract's folder")
	errSameName = errors.New("two parts of the contract have one name")
)

func main() {
	if err := run(os.Args[1], os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func run(file string, out io.Writer) (failed error) {
	dir := filepath.Dir(file)
	root, err := os.OpenRoot(dir) // refuses «..» and links that leave the folder
	if err != nil {
		return fmt.Errorf("open the contract's folder: %w", err)
	}
	defer func() { failed = errors.Join(failed, root.Close()) }()
	loader := openapi3.NewLoader()
	loader.IsExternalRefsAllowed = true
	loader.ReadFromURIFunc = func(_ *openapi3.Loader, ref *url.URL) ([]byte, error) { return inside(root, dir, ref) }
	doc, err := loader.LoadFromFile(file)
	if err != nil {
		return fmt.Errorf("read the contract: %w", err)
	}
	taken := own(doc.Components, filepath.ToSlash(file))
	doc.InternalizeRefs(context.Background(), func(_ *openapi3.T, ref openapi3.ComponentRef) string {
		name := ref.RefString()
		if at := strings.LastIndex(name, "#/"); at >= 0 && at+2 < len(name) {
			name = path.Base(name)
		} else {
			name = strings.TrimSuffix(path.Base(name), path.Ext(name))
		}
		taken.claim(ref.CollectionName(), name, ref.RefPath())
		return name
	})
	if taken.clash != nil {
		return taken.clash
	}
	return write(doc, out)
}

// inside reads one file of the contract's folder. An address of the network is not read at all.
func inside(root *os.Root, dir string, ref *url.URL) ([]byte, error) {
	if ref.Scheme != "" || ref.Host != "" {
		return nil, fmt.Errorf("%w: %s", errOutside, ref)
	}
	name, err := filepath.Rel(dir, filepath.FromSlash(ref.Path))
	if err != nil {
		return nil, fmt.Errorf("%w: %s", errOutside, ref.Path)
	}
	data, err := root.ReadFile(name)
	if err != nil {
		return nil, fmt.Errorf("%s (a $ref stays inside %s): %w", ref.Path, dir, err)
	}
	return data, nil
}

// names keeps where each «kind/name» of components comes from.
type names struct {
	from  map[string]string
	clash error
}

func (n *names) claim(kind, name string, from *url.URL) {
	if from == nil {
		return
	}
	from.Path = path.Clean(from.Path)
	key, source := kind+"/"+name, from.String()
	switch before, ok := n.from[key]; {
	case !ok:
		n.from[key] = source
	case before != source && n.clash == nil:
		n.clash = fmt.Errorf("%w, %s: %s and %s; rename one of them", errSameName, key, before, source)
	}
}

// own claims the names the root file gives: its parts are there before any reference is followed.
func own(parts *openapi3.Components, file string) *names {
	n := &names{from: map[string]string{}}
	if parts == nil {
		return n
	}
	ownOf(n, file, parts.Schemas)
	ownOf(n, file, parts.Parameters)
	ownOf(n, file, parts.Headers)
	ownOf(n, file, parts.RequestBodies)
	ownOf(n, file, parts.Responses)
	ownOf(n, file, parts.SecuritySchemes)
	ownOf(n, file, parts.Examples)
	ownOf(n, file, parts.Links)
	ownOf(n, file, parts.Callbacks)
	return n
}

func ownOf[M ~map[string]R, R openapi3.ComponentRef](n *names, file string, parts M) {
	for name, part := range parts {
		from := part.RefPath()
		if part.RefString() == "" {
			from = &url.URL{Path: file, Fragment: "/components/" + part.CollectionName() + "/" + name}
		}
		n.claim(part.CollectionName(), name, from)
	}
}

// write prints the joined contract after it has been read back and checked: no reference out of it, a valid document.
// Examples are not judged here — that is the contract's linter.
func write(doc *openapi3.T, out io.Writer) error {
	tree, err := doc.MarshalYAML()
	if err != nil {
		return fmt.Errorf("join the contract: %w", err)
	}
	text, err := yaml.Marshal(tree)
	if err != nil {
		return fmt.Errorf("write the contract: %w", err)
	}
	joined, err := openapi3.NewLoader().LoadFromData(text)
	if err != nil {
		return fmt.Errorf("check the joined contract: %w", err)
	}
	if err := joined.Validate(context.Background(), openapi3.DisableExamplesValidation()); err != nil {
		return fmt.Errorf("check the joined contract: %w", err)
	}
	if _, err := out.Write(text); err != nil {
		return fmt.Errorf("write the contract: %w", err)
	}
	return nil
}
