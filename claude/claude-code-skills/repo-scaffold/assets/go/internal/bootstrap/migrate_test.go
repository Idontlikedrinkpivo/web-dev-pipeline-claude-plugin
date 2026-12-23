package bootstrap_test

import (
	"regexp"
	"strings"
	"sync"
	"testing"
	"testing/fstest"
	"time"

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

func TestMigrateStopsAtAnUnfinishedIndexUntilAPersonDropsIt(t *testing.T) {
	address := testdb.Empty(t)
	pool := testdb.Open(t, address)
	files := fstest.MapFS{"0001_init.sql": {Data: []byte("CREATE TABLE things (id int, name text);")}}
	if err := bootstrap.Migrate(t.Context(), address, files); err != nil {
		t.Fatal(err)
	}
	if _, err := pool.Exec(t.Context(), "INSERT INTO things VALUES (1, 'twin'), (2, 'twin')"); err != nil {
		t.Fatal(err)
	}
	files["0002_index.sql"] = &fstest.MapFile{Data: []byte("CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS things_name_key ON things (name);")}
	if err := bootstrap.Migrate(t.Context(), address, files); err == nil || !strings.Contains(err.Error(), "could not create unique index") {
		t.Fatal("the twins have to stop the index:", err)
	}
	err := bootstrap.Migrate(t.Context(), address, files)
	if err == nil {
		t.Fatal("the unfinished index was taken for a ready one")
	}
	command := regexp.MustCompile(`DROP INDEX CONCURRENTLY \S+\.things_name_key;`).FindString(err.Error())
	if command == "" {
		t.Fatal("no command to run:", err)
	}
	for _, sql := range []string{"DELETE FROM things WHERE id = 2", command} {
		if _, err := pool.Exec(t.Context(), sql); err != nil {
			t.Fatal(sql, err)
		}
	}
	if err := bootstrap.Migrate(t.Context(), address, files); err != nil {
		t.Fatal(err)
	}
}

func TestMigrateDoesNotOfferToDropAnIndexThatIsBeingBuilt(t *testing.T) {
	address := testdb.Empty(t)
	pool := testdb.Open(t, address)
	files := fstest.MapFS{"0001_init.sql": {Data: []byte("CREATE TABLE things (id int, name text);")}}
	if err := bootstrap.Migrate(t.Context(), address, files); err != nil {
		t.Fatal(err)
	}
	writer, err := pool.Begin(t.Context()) // the index waits for the end of this transaction
	if err != nil {
		t.Fatal(err)
	}
	if _, err := writer.Exec(t.Context(), "INSERT INTO things VALUES (1, 'one')"); err != nil {
		t.Fatal(err)
	}
	built := make(chan error, 1)
	go func() {
		_, err := pool.Exec(t.Context(), "CREATE INDEX CONCURRENTLY things_name ON things (name)")
		built <- err
	}()
	for begun := false; !begun; time.Sleep(10 * time.Millisecond) {
		if err := pool.QueryRow(t.Context(), "SELECT EXISTS (SELECT FROM pg_indexes WHERE indexname = 'things_name')").Scan(&begun); err != nil {
			t.Fatal(err)
		}
	}
	err = bootstrap.Migrate(t.Context(), address, files)
	if err == nil || !strings.Contains(err.Error(), "another session") || strings.Contains(err.Error(), "DROP") {
		t.Error("want an advice to wait:", err)
	}
	if err := writer.Rollback(t.Context()); err != nil {
		t.Fatal(err)
	}
	if err := <-built; err != nil {
		t.Fatal(err)
	}
	if err := bootstrap.Migrate(t.Context(), address, files); err != nil {
		t.Fatal(err)
	}
}

func TestMigrateRefusesAnAddressWithoutASchema(t *testing.T) {
	if err := bootstrap.Migrate(t.Context(), "postgres://u@127.0.0.1:1/db", fstest.MapFS{}); err == nil {
		t.Fatal("the tables would go to public")
	}
}
