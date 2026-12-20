package bootstrap

import (
	"reflect"
	"slices"
	"testing"

	"example.com/service/internal/api"
	"github.com/getkin/kin-openapi/openapi3"
)

// The generated code holds the paths, the fields and the statuses to the contract, so what is left to see is which
// operations no area serves yet. The list is in the log (go test -v), and the last unit of the plan empties it.
func TestContractOperationsNotServedYet(t *testing.T) {
	has, missing := served(operations{}), []string{}
	for method := range reflect.TypeFor[api.StrictServerInterface]().Methods() {
		if !has[method.Name] {
			missing = append(missing, method.Name)
		}
	}
	slices.Sort(missing)
	t.Logf("not served yet: %d %v", len(missing), missing)
}

// Without it an operation of an area would silently answer «not served yet».
func TestOperationOfAnAreaIsServed(t *testing.T) {
	type area struct{ api.StrictServerInterface }
	if got := served(struct {
		area
		notServed
	}{}); len(got) != reflect.TypeFor[api.StrictServerInterface]().NumMethod() {
		t.Errorf("served: %v", got)
	}
}

func TestRoutesBeginAtThePathOfTheServerAddress(t *testing.T) {
	for address, want := range map[string]string{"/api": "/api", "/": "", "https://shop.example.org/v1/": "/v1", "https://shop.example.org": ""} {
		if got, err := basePath(openapi3.Servers{{URL: address}}); err != nil || got != want {
			t.Errorf("%s: %q %v", address, got, err)
		}
	}
	if got, err := basePath(nil); err != nil || got != "" {
		t.Errorf("no address: %q %v", got, err)
	}
}
