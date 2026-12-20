// Package config reads the environment. The type, the default and «required» of a variable are the tag of its field,
// everything people read about it is its row in describe.go; cmd/envdoc joins the two into the files for the operators.
package config

import (
	"errors"
	"fmt"
	"log/slog"
	"net/netip"
	"reflect"
	"strings"
	"time"

	"github.com/caarlos0/env/v11"
)

// Database is what both the service and the migrations read.
type Database struct {
	URL      string     `env:"DATABASE_URL,notEmpty"`
	LogLevel slog.Level `env:"LOG_LEVEL" envDefault:"info"`
}

// Service is the whole environment of the service. An empty value is an unset one.
type Service struct {
	Database
	AppEnv          AppEnv         `env:"APP_ENV,notEmpty"`
	Port            uint16         `env:"PORT" envDefault:"8080"`
	ShutdownTimeout Seconds        `env:"SHUTDOWN_TIMEOUT_SEC" envDefault:"25"`
	TrustedProxies  []netip.Prefix `env:"TRUSTED_PROXIES"`
	// from the image, not from the operator: no row in describe.go
	Version string `env:"APP_VERSION" envDefault:"dev"`
	Commit  string `env:"CI_COMMIT_SHORT_SHA" envDefault:"unknown"`
}

// Load reads the environment. The error names the variables and never their values: one of them may be a secret.
func Load[T Service | Database]() (T, error) {
	cfg, err := env.ParseAs[T]()
	if err == nil {
		return cfg, nil
	}
	return cfg, fmt.Errorf("invalid environment: %s", strings.Join(wrongNames(reflect.TypeFor[T](), err), ", "))
}

func wrongNames(of reflect.Type, err error) []string {
	all, ok := errors.AsType[env.AggregateError](err)
	if !ok {
		return []string{"cannot be read"}
	}
	var names []string
	for _, one := range all.Errors {
		if e, ok := errors.AsType[env.EmptyVarError](one); ok {
			names = append(names, e.Key)
		} else if e, ok := errors.AsType[env.ParseError](one); ok {
			names = append(names, keyOf(of, e.Name))
		} else {
			names = append(names, fmt.Sprintf("%T", one))
		}
	}
	return names
}

func keyOf(of reflect.Type, field string) string {
	f, ok := of.FieldByName(field)
	if !ok {
		return field
	}
	key, _, _ := strings.Cut(f.Tag.Get("env"), ",")
	return key
}

// AppEnv tells where the service runs; stubs of outside systems are allowed in Test only.
type AppEnv string

// The environments.
const (
	Test AppEnv = "test"
	Dev  AppEnv = "dev"
	Prod AppEnv = "prod"
)

// UnmarshalText refuses any other value.
func (e *AppEnv) UnmarshalText(text []byte) error {
	switch v := AppEnv(text); v {
	case Test, Dev, Prod:
		*e = v
		return nil
	default:
		return errors.New("not test, dev or prod")
	}
}

// Seconds is a duration written as a whole number of seconds, from 1 to 25: less than the 30 s Kubernetes gives a pod.
type Seconds time.Duration

// UnmarshalText reads the number.
func (s *Seconds) UnmarshalText(text []byte) error {
	d, err := time.ParseDuration(string(text) + "s")
	if err != nil || d < time.Second || d > 25*time.Second {
		return errors.New("not a number of seconds from 1 to 25")
	}
	*s = Seconds(d)
	return nil
}
