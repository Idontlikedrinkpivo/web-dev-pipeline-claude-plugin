# Common OpenAPI Patterns

## Contents

- [Pagination](#pagination)
- [Problem Details (RFC 9457, obsoletes RFC 7807)](#problem-details-rfc-9457-obsoletes-rfc-7807)
- [File Upload](#file-upload)
- [Callbacks](#callbacks)
- [HATEOAS Links](#hateoas-links)
- [Sorting and Filtering](#sorting-and-filtering)
- [Versioning Patterns](#versioning-patterns)
- [Rate Limiting Headers](#rate-limiting-headers)
- [Idempotency Key](#idempotency-key)

## Pagination

### Cursor-based (recommended for large datasets)

The page schema `ResourcePage` has one copy: `base-schemas.md` → Collection page. Here only its query
parameters:

```yaml
components:
  parameters:
    CursorParam:
      name: cursor
      in: query
      schema:
        type: string
    LimitParam:
      name: limit
      in: query
      schema:
        type: integer
        format: int32
        minimum: 1
        maximum: 100
        default: 20
```

### Offset-based
```yaml
components:
  schemas:
    OffsetPage:
      type: object
      required: [items, total, page, page_size]
      properties:
        items:
          type: array
          items: {}
        total:
          type: integer
          format: int64
        page:
          type: integer
          format: int32
        page_size:
          type: integer
          format: int32
        total_pages:
          type: integer
          format: int32

  parameters:
    PageParam:
      name: page
      in: query
      schema:
        type: integer
        default: 1
        minimum: 1
    PageSizeParam:
      name: page_size
      in: query
      schema:
        type: integer
        default: 20
        minimum: 1
        maximum: 100
```

---

## Problem Details (RFC 9457, obsoletes RFC 7807)

The `Problem` schema and the shared error responses live in
`base-schemas.md` — one copy, the one every spec uses. Do not take a
variant from elsewhere: a second error shape is a `ломает` change for
every client (SKILL.md → Step 3).

---

## File Upload

### Multipart form (file + metadata)
```yaml
paths:
  /uploads:
    post:
      summary: Upload a file
      requestBody:
        required: true
        content:
          multipart/form-data:
            schema:
              type: object
              additionalProperties: false
              required: [file]
              properties:
                file:
                  type: string
                  format: binary
                  description: File to upload (max 10MB)
                description:
                  type: string
                  maxLength: 500
                tags:
                  type: array
                  items:
                    type: string
            encoding:
              file:
                contentType: image/png, image/jpeg, application/pdf
      responses:
        "201":
          description: File uploaded
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/UploadedFile"
```

### Binary upload (raw body)
```yaml
paths:
  /files/{file_id}/content:
    put:
      summary: Replace file content
      parameters:
        - name: file_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/octet-stream:
            schema:
              type: string
              format: binary
      responses:
        "204":
          description: Content replaced
```

---

## Callbacks

OpenAPI 3.0 has no top-level `webhooks:` key. An inbound call the API
asks the client to receive is a `callbacks` entry on the operation that
registers it. Do not emit `webhooks:`.

```yaml
paths:
  /orders:
    post:
      operationId: createOrder
      responses:
        "201":
          description: Order created
      callbacks:
        orderCreated:
          "{$request.body#/callback_url}":
            post:
              summary: New order notification
              parameters:
                - $ref: "#/components/parameters/WebhookSignature"
                - $ref: "#/components/parameters/WebhookTimestamp"
              requestBody:
                required: true
                content:
                  application/json:
                    schema:
                      $ref: "#/components/schemas/OrderEvent"
              responses:
                "200":
                  description: Webhook acknowledged
                "401":
                  description: Missing or invalid signature
```

### Webhook signature verification

Every inbound webhook needs a way for the receiver to prove the sender is
who it claims — an unsigned webhook is an unauthenticated write endpoint.
Document the header, not just the payload:

```yaml
components:
  parameters:
    WebhookSignature:
      name: X-Webhook-Signature
      in: header
      required: true
      description: |
        HMAC-SHA256 of "<X-Webhook-Timestamp>.<raw request body>",
        hex-encoded, prefixed "sha256=", using the per-endpoint signing
        secret. Verify before parsing the body; reject with 401 on
        mismatch — do not process on a bad signature.
      schema:
        type: string
        example: "sha256=5257a869e7ecebeda32affa62cdca3fa51cad7e77a0e56ff536d0ce8e1e08d5"
    WebhookTimestamp:
      name: X-Webhook-Timestamp
      in: header
      required: true
      description: |
        Unix timestamp the payload was signed at. Reject if outside a
        tolerance window (e.g. 5 minutes) to block replay of a captured
        signed request.
      schema:
        type: string
```

Include the timestamp in the signed payload (`timestamp + "." + body`), not
just the body alone — a signature over the body only does not prevent replay.

---

## HATEOAS Links

```yaml
components:
  schemas:
    Link:
      type: object
      properties:
        href:
          type: string
          format: uri
        rel:
          type: string
        method:
          type: string
          enum: [GET, POST, PUT, PATCH, DELETE]

    ResourceWithLinks:
      allOf:
        - $ref: "#/components/schemas/Resource"
        - type: object
          properties:
            _links:
              type: object
              additionalProperties:
                $ref: "#/components/schemas/Link"
              example:
                self:
                  href: /users/123
                  rel: self
                  method: GET
                update:
                  href: /users/123
                  rel: update
                  method: PATCH
```

---

## Sorting and Filtering

The `enum` is the whole list of what the operation sorts by, each column with the directions it allows, so the
contract check refuses any other value before a query is built. The columns differ, so each list has its own
parameter. A value the caller's role may not use is the use case's validation error, never the default order.
Several columns in one request only where the SRS asks: then `type: array` with this `enum` on `items`,
`style: form`, `explode: false`.

```yaml
components:
  parameters:
    BookingSortParam:
      name: sort
      in: query
      description: "Sort order; a leading - is descending"
      schema:
        type: string
        enum: [created_at, -created_at, starts_at, -starts_at]
        default: -created_at

    RoomFilterParam:
      name: room_id
      in: query
      description: "Bookings of this room only"
      schema:
        type: string
        format: uuid
```

Each filter is its own parameter, named as the property it filters by: one free-form `filter` object would accept any key,
and the contract test could not catch a filter the API does not have.

---

## Versioning Patterns

Only for an API with external consumers (SKILL.md, Step 2 → Contract
version). An API called only by the project's own client has no version in
the path, and its `info.version` is the service version.

### Major in the path
```yaml
info:
  version: "2.1.0"   # the contract's own SemVer; its major is the newest path
servers:
  - url: /v1   # relative; a host only when the SRS or the user named it
  - url: /v2
```

A breaking change opens the next major path beside the old one. The old
major's operations stay, marked `deprecated: true`, until its announced
sunset; an addition raises the minor inside the current major. Header or
query-parameter versioning only when the existing spec already uses it.

---

## Rate Limiting Headers

Document rate limit headers in responses:
```yaml
components:
  headers:
    X-RateLimit-Limit:
      description: Maximum requests per window
      schema:
        type: integer
    X-RateLimit-Remaining:
      description: Remaining requests in current window
      schema:
        type: integer
    X-RateLimit-Reset:
      description: UTC epoch seconds when window resets
      schema:
        type: integer
        format: int64
```

Apply to responses:
```yaml
responses:
  "200":
    headers:
      X-RateLimit-Limit:
        $ref: "#/components/headers/X-RateLimit-Limit"
      X-RateLimit-Remaining:
        $ref: "#/components/headers/X-RateLimit-Remaining"
      X-RateLimit-Reset:
        $ref: "#/components/headers/X-RateLimit-Reset"
```

---

## Idempotency Key

```yaml
components:
  parameters:
    IdempotencyKey:
      name: Idempotency-Key
      in: header
      required: false
      description: |
        Client-generated UUID for idempotent POST requests.
        Same key returns cached response if request was already processed.
        Same key with other data is refused: IDEMPOTENCY_KEY_REUSED.
      schema:
        type: string
        format: uuid
        example: 123e4567-e89b-12d3-a456-426614174000
```