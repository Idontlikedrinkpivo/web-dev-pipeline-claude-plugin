// Command server serves the API. `server healthcheck` asks the running one whether it is ready: the image has no
// other program that could.
package main

import (
	"context"
	"log/slog"
	"os"
	"os/signal"
	"syscall"

	"example.com/service/internal/bootstrap"
	"example.com/service/internal/config"
)

func main() {
	cfg, err := config.Load[config.Service]()
	log := bootstrap.NewLogger(os.Stdout, cfg.LogLevel)
	slog.SetDefault(log) // a library that writes to the standard log writes JSON too
	if err == nil {
		ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGTERM, os.Interrupt)
		if len(os.Args) > 1 && os.Args[1] == "healthcheck" {
			err = bootstrap.Healthcheck(ctx, cfg.Port)
		} else {
			err = bootstrap.Run(ctx, cfg, log)
		}
		stop()
	}
	if err != nil {
		log.Error("service stopped", slog.Any("err", err))
		os.Exit(1)
	}
}
