// Command migrate brings the database to the last file of documentation/db/migrations.
package main

import (
	"context"
	"flag"
	"log/slog"
	"os"
	"os/signal"
	"syscall"

	"example.com/service/internal/bootstrap"
	"example.com/service/internal/config"
)

func main() {
	dir := flag.String("dir", "documentation/db/migrations", "the folder of the migrations")
	flag.Parse()
	cfg, err := config.Load[config.Database]()
	log := bootstrap.NewLogger(os.Stdout, cfg.LogLevel)
	if err == nil {
		ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGTERM, os.Interrupt)
		err = bootstrap.Migrate(ctx, cfg.URL, os.DirFS(*dir))
		stop()
	}
	if err != nil {
		log.Error("migration failed", slog.Any("err", err))
		os.Exit(1)
	}
	log.Info("database is up to date")
}
