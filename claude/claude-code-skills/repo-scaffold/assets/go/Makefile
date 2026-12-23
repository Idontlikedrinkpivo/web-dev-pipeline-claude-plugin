# Команды проекта. Тестам с базой нужен TEST_DATABASE_URL — тестовый сервер PostgreSQL, не стенд.
GO_DIR := .
DOCS := documentation
COVERAGE_MIN := 80
# поиск ошибок одновременного доступа; ему нужен компилятор C, без него и без Docker — make test RACE=
RACE ?= -race
# the folder may have a space in its name: make cuts a target at it, so targets are relative and commands quote
GEN := $(CURDIR)/.gen
export PATH := $(CURDIR)/bin:$(PATH)

.PHONY: tools gen gen-check lint lint-boundaries typecheck test cover check migrate env-doc env-check

tools: ## линтеры и генератор запросов в bin/, версии закреплены здесь
	GOBIN="$(CURDIR)/bin" go install github.com/golangci/golangci-lint/v2/cmd/golangci-lint@v2.16.0
	GOBIN="$(CURDIR)/bin" go install github.com/fe3dback/go-arch-lint@v1.19.3
	GOBIN="$(CURDIR)/bin" go install github.com/sqlc-dev/sqlc/cmd/sqlc@v1.31.1
	GOBIN="$(CURDIR)/bin" go install golang.org/x/tools/cmd/deadcode@v0.54.0

.gen/openapi.yaml: $(shell find $(GO_DIR)/$(DOCS)/api -name '*.yaml' 2>/dev/null)
	mkdir -p .gen
	cd $(GO_DIR) && go run ./cmd/bundle $(DOCS)/api/openapi.yaml > "$(GEN)/openapi.yaml.tmp" && mv "$(GEN)/openapi.yaml.tmp" "$(GEN)/openapi.yaml"

gen: .gen/openapi.yaml ## код из контракта и из запросов
	cd $(GO_DIR) && go tool oapi-codegen -config oapi-codegen.yaml "$(GEN)/openapi.yaml"
	cd $(GO_DIR) && sqlc generate

gen-check: .gen/openapi.yaml ## созданный код совпадает с источником
	cd $(GO_DIR) && sed 's#^output:.*#output: $(GEN)/api.gen.go#' oapi-codegen.yaml > "$(GEN)/oapi-codegen.yaml"
	cd $(GO_DIR) && go tool oapi-codegen -config "$(GEN)/oapi-codegen.yaml" "$(GEN)/openapi.yaml"
	cd $(GO_DIR) && diff -q "$(GEN)/api.gen.go" internal/api/api.gen.go && sqlc diff

lint: lint-boundaries ## линтеры, слои, недостижимый код
	cd $(GO_DIR) && golangci-lint run ./...
	cd $(GO_DIR) && unused="$$(deadcode -test -filter '$(shell cd $(GO_DIR) && go list -m)' ./... | grep -vE 'internal/(api|shared/db)/' || true)"; \
		if [ -n "$$unused" ]; then echo "$$unused"; exit 1; fi

lint-boundaries:
	cd $(GO_DIR) && go-arch-lint check --project-path .

typecheck: gen-check ## тесты собираются вместе с кодом, в go.mod нет лишнего
	cd $(GO_DIR) && go mod tidy -diff
	cd $(GO_DIR) && go vet ./...

test: ## -v — иначе не видно ни числа тестов, ни пропущенных; -count=1 — ответ базы в кэш тестов не попадает
	cd $(GO_DIR) && go test $(RACE) -count=1 -v ./...

cover: ## весь набор с порогом покрытия; созданный код не считается
	cd $(GO_DIR) && go test $(RACE) -count=1 -v -coverpkg=./internal/... -coverprofile="$(GEN)/cover.out" ./...
	cd $(GO_DIR) && grep -vE '/internal/(api|shared/db|testdb)/' "$(GEN)/cover.out" > "$(GEN)/cover.own.out"
	cd $(GO_DIR) && go tool cover -func="$(GEN)/cover.own.out" | awk '/^total:/ {print "coverage " $$3 ", at least $(COVERAGE_MIN)%"; exit($$3 + 0 < $(COVERAGE_MIN))}'

check: lint typecheck test

migrate:
	cd $(GO_DIR) && go run ./cmd/migrate -dir $(DOCS)/db/migrations

env-doc: ## файлы переменных из описания в internal/config
	cd $(GO_DIR) && go run ./cmd/envdoc

env-check:
	cd $(GO_DIR) && go run ./cmd/envdoc -check
