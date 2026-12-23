# Backend image: Go

Read with `images.md`, which holds the rules of every image: the pinned bases, the question about a shell, `.dockerignore`, the hand-over.

```dockerfile
# golang: the version of go.mod, patch release included
FROM --platform=$BUILDPLATFORM golang:<pinned>-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download && go mod verify
COPY . .
ARG TARGETOS TARGETARCH
RUN CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH go build -trimpath -ldflags="-s -w" -tags timetzdata -o /out/ ./cmd/server ./cmd/migrate

FROM alpine:<pinned>
WORKDIR /app
COPY --from=build /out/server /out/migrate /app/
# cmd/migrate reads this path
COPY documentation/db/migrations ./documentation/db/migrations
ARG APP_VERSION=dev CI_COMMIT_SHORT_SHA=unknown
ENV APP_VERSION=$APP_VERSION CI_COMMIT_SHORT_SHA=$CI_COMMIT_SHORT_SHA
USER 10001
EXPOSE 8080
CMD ["/app/server"]
```

- **The compiler runs on the builder's processor and writes files for the target's**: `$BUILDPLATFORM`, `TARGETOS` and
  `TARGETARCH` are Docker's own, from `--platform` of the build. Without them an `amd64` build on Apple silicon runs
  the compiler under emulation. A digest on this base is the image index's: one architecture's digest would bring the
  emulation back. `go mod verify` stops the build when a module in the cache was changed after its download.
- **Without a shell** — the last stage is `FROM gcr.io/distroless/static-debian<N>:nonroot@sha256:<digest>` with
  `USER 65532`; nothing else changes, because the binary needs no runtime. `static` is enough only with
  `CGO_ENABLED=0`.
- **A module in `backend/`**: the build context stays the repository root, for the migrations; the build stage copies
  `backend/go.mod backend/go.sum ./` and then `backend/ .`.
- **`-tags timetzdata`** puts the time zones into the binary: neither base is sure to have them, and
  `time.LoadLocation("Europe/Moscow")` works on the developer's machine and fails in the container.
- **Only the two binaries** and the migrations: no Go sources, no `go.mod`. `image_preflight.py contents` finds them.
- The app's files belong to root and the process only reads them; the numeric user needs no entry in `/etc/passwd`.
- `.dockerignore` gets three lines more than the common ones, above the secrets, which stay last: `**/*_test.go`,
  `**/.gen`, `**/bin`.

## The version

`APP_VERSION` of the image, its tag and the kit's folder come from the root file `VERSION`, one line with the number:
`go.mod` has no field for it. Where `images.md` reads the manifest's version, `scripts/build-images.sh` has

```sh
APP_VERSION="$(cat VERSION)"
```

and the build gets it as the same `--build-arg`.

## In compose

```yaml
  migrate:
    command: ["/app/migrate"]
  backend:
    environment:
      GOMEMLIMIT: <90% of the memory limit>MiB
    healthcheck:
      test: ["CMD", "/app/server", "healthcheck"]
```

- **The healthcheck is the binary's own subcommand**: it asks `/health/ready` on `PORT` and exits 0 or 1. The image
  has no other program that speaks HTTP, and one put in for this alone would be one more thing to scan. It reads the
  same environment as the service, so it needs nothing in `test:`.
- **`GOMEMLIMIT`** makes the collector work harder near the limit instead of letting the container be killed. Like Node's
  flag it is set in compose and in DEPLOY.md's «Ресурсы», never in the image: the limit is the operators'.
- `GOMAXPROCS` is not set: Go reads the container's CPU limit itself.
- A corporate CA: `SSL_CERT_FILE` with the path of the mounted bundle, as for Python.
- `scripts/image-smoke.sh`, where it needs an HTTP client or a small DNS server in a container, takes a pinned `python:<version>-slim`
  for them: the backend image has no interpreter.
