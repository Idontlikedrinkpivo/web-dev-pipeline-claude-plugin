package config

import (
	"fmt"
	"slices"

	"github.com/caarlos0/env/v11"
)

// The blocks of the kit file, in its order.
const (
	BlockService  = "backend и migrate"
	BlockFrontend = "frontend"
)

// Variable is one variable as the operators see it.
type Variable struct {
	Name, Block string
	Required    bool
	Note        string // «Обязательна» when the answer is conditional: «да, при AUTH_MODE=external»
	Secret      bool
	Default     string
	Prod        string // the value in the kit file: a real one, or empty / <заглушка> for a secret
	Purpose     string // one line, with a capital
	Example     string
	Details     string
}

func described() []Variable {
	return []Variable{
		{
			Name: "ALLOWED_HOSTS", Block: BlockService, Purpose: "Имена, под которыми открывают приложение; запрос с другим Host получает 421",
			Example: "`shop.example.org,www.example.org`", Details: "через запятую, без порта; пусто — Host не проверяется; пробы и /metrics не проверяются",
		},
		{
			Name: "APP_ENV", Block: BlockService, Prod: "prod", Purpose: "Среда приложения: test, dev или prod",
			Example: "`prod`", Details: "без неё процесс не стартует; заглушки внешних систем разрешены только в test",
		},
		{ //nolint:gosec // an address with placeholders, not a password
			Name: "DATABASE_URL", Block: BlockService, Secret: true, Prod: "postgres://<пользователь>:<пароль>@<хост>:5432/<база>?options=-csearch_path%3D<схема>",
			Purpose: "Подключение к PostgreSQL", Example: "`postgres://user:***@host:5432/db?options=-csearch_path%3D<схема>`",
			Details: "у migrate — учётка-владелец схемы, у backend — учётка только для данных; без search_path процесс не стартует",
		},
		{
			Name: "LOG_LEVEL", Block: BlockService, Prod: "info", Purpose: "Подробность логов: debug, info, warn, error",
			Example: "`info`", Details: "значение вне списка — процесс не стартует",
		},
		{
			Name: "PORT", Block: BlockService, Prod: "8080", Purpose: "Порт приложения",
			Example: "`8080`", Details: "порт контейнера; снаружи его открывает frontend",
		},
		{
			Name: "SHUTDOWN_TIMEOUT_SEC", Block: BlockService, Prod: "25", Purpose: "Сколько секунд дорабатывать запросы после SIGTERM",
			Example: "`25`", Details: "от 1 до 25 — меньше 30 с grace period пода",
		},
		{
			Name: "TRUSTED_PROXIES", Block: BlockService, Purpose: "Сети прокси, чьим заголовкам X-Forwarded-For верит приложение",
			Example: "`10.0.0.0/8,192.168.0.0/16`", Details: "через запятую; пусто — не верит никому",
		},
	}
}

// fromImage are the variables of the image: the operators do not set them.
func fromImage(name string) bool { return name == "APP_VERSION" || name == "CI_COMMIT_SHORT_SHA" }

// once refuses a name described twice: the files would take the first row and silently lose the other.
func once(lists ...[]Variable) error {
	seen := map[string]bool{}
	for _, v := range slices.Concat(lists...) {
		if seen[v.Name] {
			return fmt.Errorf("%s is described twice", v.Name)
		}
		seen[v.Name] = true
	}
	return nil
}

// Variables joins the tags of Service with the descriptions, in the order of describe.go.
func Variables() ([]Variable, error) {
	fields, err := env.GetFieldParams(&Service{})
	if err != nil {
		return nil, fmt.Errorf("read the tags: %w", err)
	}
	vars := described()
	if err := once(vars, Stand(), Frontend()); err != nil {
		return nil, err
	}
	for _, f := range fields {
		at := slices.IndexFunc(vars, func(v Variable) bool { return v.Name == f.OwnKey })
		switch {
		case fromImage(f.OwnKey):
		case at < 0:
			return nil, fmt.Errorf("%s has no row in describe.go", f.OwnKey)
		default:
			vars[at].Default, vars[at].Required = f.DefaultValue, f.NotEmpty && !f.HasDefaultValue
		}
	}
	for _, v := range vars {
		if !slices.ContainsFunc(fields, func(f env.FieldParams) bool { return f.OwnKey == v.Name }) {
			return nil, fmt.Errorf("%s is described and not read by anything", v.Name)
		}
	}
	return vars, nil
}
