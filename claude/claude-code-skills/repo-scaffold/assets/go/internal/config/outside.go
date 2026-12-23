package config

// LocalFile is what one .local file may hold: secrets and the values of this machine.
type LocalFile struct {
	Name string
	Keys []LocalKey
}

// LocalKey is a variable of a .local file with its value in the root .env.example.
type LocalKey struct{ Name, Value string }

// Stand are the variables that only a compose file reads.
func Stand() []Variable {
	return []Variable{
		{Name: "DEV_BIND", Purpose: "На каком интерфейсе открыт стенд dev: 127.0.0.1 или 0.0.0.0"},
		{Name: "DEV_DB_PASSWORD", Secret: true, Purpose: "Пароль PostgreSQL стенда dev"},
		{Name: "TEST_DATABASE_URL", Secret: true, Required: true, Purpose: "База для тестов на этой машине, в имени есть test"},
	}
}

// LocalFiles are the .local files of the project.
func LocalFiles() []LocalFile {
	return []LocalFile{
		{Name: ".env.test.local", Keys: []LocalKey{{Name: "TEST_DATABASE_URL"}}},
		{Name: ".env.dev.local", Keys: []LocalKey{{Name: "DEV_BIND", Value: "127.0.0.1"}, {Name: "DEV_DB_PASSWORD"}}},
	}
}

// Frontend are the variables of the frontend's image: in the kit file, never read by the backend. Empty without a frontend.
func Frontend() []Variable {
	return []Variable{
		{
			Name: "BACKEND_SERVICE", Block: BlockFrontend, Required: true, Prod: "backend:8080",
			Purpose: "Узел и порт backend; в Kubernetes — полное имя backend.<namespace>.svc.cluster.local:8080",
			Example: "`backend:8080`; в Kubernetes — полное имя `backend.<namespace>.svc.cluster.local:8080`",
			Details: "имя ищется DNS-сервером из `/etc/resolv.conf` пода при каждом запросе, домены поиска не применяются: в кластере короткое имя не найдётся",
		},
		{
			Name: "BACKEND_PROTOCOL", Block: BlockFrontend, Required: true, Prod: "http", Purpose: "Протокол до backend: http или https",
			Example: "`http` или `https`", Details: "`https` проверяет сертификат по `/etc/nginx/ssl/backend-ca.pem`; без файла контейнер не стартует",
		},
		{
			Name: "SECURE_MODE", Block: BlockFrontend, Required: true, Prod: "plain", Purpose: "plain — HTTP на 8080; secure — TLS на самом поде",
			Example: "`plain` или `secure`", Details: "TLS обычно у ingress; другое значение — nginx не стартует",
		},
		{
			Name: "TRUSTED_PROXY_CIDR", Block: BlockFrontend, Default: "127.0.0.1/32", Prod: "127.0.0.1/32",
			Purpose: "Сеть внешнего прокси: X-Forwarded-For и X-Forwarded-Proto принимаются только от неё",
			Example: "`10.0.0.0/8`; по умолчанию `127.0.0.1/32` — не доверять никому",
			Details: "только от неё принимаются адрес клиента и протокол. TLS снимает ваш прокси — задайте, иначе бэкенд сочтёт соединение незащищённым",
		},
	}
}
