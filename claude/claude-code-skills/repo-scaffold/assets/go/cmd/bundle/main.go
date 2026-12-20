// Command bundle prints the contract of documentation/api as one file: the generator takes the name of a type from
// components, and a reference to a file beside it has none.
package main

import (
	"context"
	"fmt"
	"os"
	"path"
	"strings"

	"github.com/getkin/kin-openapi/openapi3"
	"go.yaml.in/yaml/v4"
)

func main() {
	if err := run(os.Args[1]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func run(file string) error {
	loader := openapi3.NewLoader()
	loader.IsExternalRefsAllowed = true
	doc, err := loader.LoadFromFile(file)
	if err != nil {
		return fmt.Errorf("read the contract: %w", err)
	}
	doc.InternalizeRefs(context.Background(), func(_ *openapi3.T, ref openapi3.ComponentRef) string {
		name := ref.RefString()
		if at := strings.LastIndex(name, "#/"); at >= 0 && at+2 < len(name) {
			return path.Base(name)
		}
		return strings.TrimSuffix(path.Base(name), path.Ext(name))
	})
	tree, err := doc.MarshalYAML()
	if err != nil {
		return fmt.Errorf("join the contract: %w", err)
	}
	text, err := yaml.Marshal(tree)
	if err != nil {
		return fmt.Errorf("write the contract: %w", err)
	}
	if _, err := os.Stdout.Write(text); err != nil {
		return fmt.Errorf("write the contract: %w", err)
	}
	return nil
}
