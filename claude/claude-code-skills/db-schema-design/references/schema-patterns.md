# Situational schema patterns

Read when the SRS asks for one of these. Do not add any of them by
default: each is extra state every query must account for.

## Soft delete (only if the SRS calls for it)

```sql
ALTER TABLE orders ADD COLUMN deleted_at timestamptz;
CREATE INDEX idx_orders_active ON orders(status, created_at DESC) WHERE deleted_at IS NULL;
```

The partial index keeps the hot "active rows" query fast without indexing
deleted rows nobody reads.

## An action that happens once

A create or a payment whose repeat does harm — the requirements say «не дважды», or its operation takes an
`Idempotency-Key` — needs what recognises the repeat, in the table of what the action creates: the key under a unique
index, and beside it `request_fingerprint` (SHA-256 of the request, `text`). The key alone cannot tell a repeat from a new
request sent under an old key (`work/references/data-rules.md` → rule 4). Both are nullable where the operation
also runs without a key.

## Avoid polymorphic foreign keys

A `(type, id)` pair cannot be a `FOREIGN KEY`, so nothing stops it from
pointing at a row that does not exist.

```sql
-- ❌ no referential integrity possible
CREATE TABLE comments (id bigint GENERATED ALWAYS AS IDENTITY, commentable_type text, commentable_id bigint);

-- ✅ separate nullable FK columns with a CHECK, or separate tables entirely
CREATE TABLE comments (
    id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    post_id  bigint REFERENCES posts(id) ON DELETE CASCADE,
    photo_id bigint REFERENCES photos(id) ON DELETE CASCADE,
    CHECK ((post_id IS NOT NULL) <> (photo_id IS NOT NULL))
);
```

## JSONB — only for genuinely flexible data

```sql
attributes jsonb NOT NULL DEFAULT '{}'   -- ✅ optional, schema-less metadata
```

Never use JSONB for a field the SRS names (email, status, price) — those
are columns.

## Foreign keys in SQL

Read when the slice has a many-to-many (a junction table) or you want the shape of a one-to-many: each
reference a real `FOREIGN KEY` with its `ON DELETE` and an index on the FK column.

```sql
-- One-to-many
CREATE TABLE orders (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id    bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX idx_orders_user_id ON orders(user_id);

-- Many-to-many (junction table)
CREATE TABLE order_items (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id   bigint NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id bigint NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    quantity   int NOT NULL CHECK (quantity > 0),
    UNIQUE (order_id, product_id)
);
```
