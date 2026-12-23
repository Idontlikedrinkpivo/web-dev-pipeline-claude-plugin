package bootstrap_test

import (
	"bytes"
	"errors"
	"fmt"
	"log/slog"
	"strings"
	"testing"

	"example.com/service/internal/bootstrap"
	"github.com/jackc/pgx/v5/pgconn"
)

func TestLogKeepsTheCodesOfADatabaseErrorAndNotItsWords(t *testing.T) {
	refused := &pgconn.PgError{
		Severity: "ERROR", Code: "23505", ConstraintName: "users_email_key",
		Message: `duplicate key value violates unique constraint "users_email_key"`, Detail: "Key (email)=(ann@example.org) already exists.",
	}
	value := &pgconn.PgError{Severity: "ERROR", Code: "22P02", Message: `invalid input syntax for type integer: "ann@example.org"`}
	for name, err := range map[string]error{
		"bare": value, "wrapped": fmt.Errorf("save ann@example.org: %w", value), "joined": errors.Join(errors.New("ann@example.org"), value),
	} {
		var logs bytes.Buffer
		bootstrap.NewLogger(&logs, slog.LevelInfo).Error("request failed", slog.Any("err", err))
		line := logs.String()
		if strings.Contains(line, "ann@") || !strings.Contains(line, `"sqlstate":"22P02"`) {
			t.Errorf("%s: %s", name, line)
		}
	}
	var logs bytes.Buffer
	log := bootstrap.NewLogger(&logs, slog.LevelInfo)
	log.Error("request failed", slog.Any("err", fmt.Errorf("save: %w", refused)))
	if line := logs.String(); !strings.Contains(line, `"err":{"type":"*pgconn.PgError","sqlstate":"23505","constraint":"users_email_key"}`) {
		t.Error(line)
	}
	logs.Reset()
	log.Error("request failed", slog.Any("err", fmt.Errorf("price list: %w", errors.New("missing key"))))
	if line := logs.String(); !strings.Contains(line, `"message":"price list: missing key"`) {
		t.Error(line)
	}
}
