package bootstrap_test

import (
	"sync"
	"testing"
	"testing/fstest"

	"example.com/service/internal/bootstrap"
	"example.com/service/internal/testdb"
)

func TestSeveralCopiesMigrateAtOnce(t *testing.T) {
	address := testdb.Empty(t)
	const limits = "SET lock_timeout = '5s';\nSET statement_timeout = '15min';\n" // how a change of a table in use begins
	files := fstest.MapFS{
		"0001_init.sql":  {Data: []byte("CREATE TABLE things (id int PRIMARY KEY, name text);")},
		"0002_index.sql": {Data: []byte("-- an index of a table in use\n" + limits + "CREATE INDEX CONCURRENTLY things_name ON things (name);")},
		"0003_check.sql": {Data: []byte(limits + "ALTER TABLE things ADD CONSTRAINT things_name_set CHECK (name <> '') NOT VALID;")},
	}
	var wg sync.WaitGroup
	for range 3 {
		wg.Go(func() {
			if err := bootstrap.Migrate(t.Context(), address+"&pool_max_conns=2", files); err != nil {
				t.Error(err)
			}
		})
	}
	wg.Wait()
	pool := testdb.Open(t, address)
	var version, indexes int
	err := pool.QueryRow(t.Context(), "SELECT (SELECT version FROM schema_version), (SELECT count(*) FROM pg_indexes WHERE indexname = 'things_name')").
		Scan(&version, &indexes)
	if err != nil || version != 3 || indexes != 1 {
		t.Fatal(version, indexes, err)
	}
}

func TestMigrateRefusesAnAddressWithoutASchema(t *testing.T) {
	if err := bootstrap.Migrate(t.Context(), "postgres://u@127.0.0.1:1/db", fstest.MapFS{}); err == nil {
		t.Fatal("the tables would go to public")
	}
}
