# Password login with JWT

Read this only when the task implements registration, login or protected routes. The decisions themselves — token kind and lifetime, where the token travels, hashing, roles — come from architecture §1 «Решения по безопасности», or, with no architecture document, from the existing code or the user. If those name an external identity provider (SSO), the token is the issuer's: check it by the issuer's keys as §1 says, and of this file only the guard rules (401 / 403, role from the database) apply. With server-side sessions the token rules do not apply (`redis/SKILL.md` → Sessions), the rest does.

## Libraries (house choice)

- Tokens: PyJWT (`import jwt`). Password hashing: `pwdlib` with the Argon2 extra (`PasswordHash`). Not `python-jose`, `passlib` or `bcrypt` directly, and never a bare `hashlib` digest for passwords.
- Check current releases and the signatures you call against the installed versions (`version-checks.md` → Auth libraries).

## Where the pieces live

| Piece | With an architecture document | Brownfield |
|---|---|---|
| Hash / verify password | adapter behind a `PasswordHasher` port; the use case calls the port | the repo's auth module (e.g. `src/auth/service.py`) |
| Issue / decode token | adapter behind a `TokenIssuer` (or the foundation §4 name) port | same module |
| `get_current_user`, `CurrentUser`, `CurrentAdmin` | `adapters/http/` dependencies; the user is loaded through the repository port | `src/auth/dependencies.py` or where the repo keeps them |
| Login / register routes | router factory in `adapters/http/`, calling use cases built in `bootstrap/` | the repo's auth router |

## Rules

- `SECRET_KEY` comes from settings with no default; no literal signing key anywhere in the code; it is a settings field marked `secret` (env:doc lists it, empty, in `.env.example`). Tests set a test value before importing the app.
- Login: a `POST` route whose body is the one the contract describes — as a rule JSON, a request model; the contract test compares the body's type. Only where the contract (or the existing repo) describes a form login does it take `OAuth2PasswordRequestForm` (the `username` field carries the email), with `OAuth2PasswordBearer(tokenUrl=...)` naming that route's full path. With a JSON login the guard reads the token by `HTTPBearer(auto_error=False)` and raises the 401 itself.
- Timing-safe check: when no user matches, still verify the password against a precomputed dummy hash before answering 401, so an unknown email and a wrong password cost the same time.
- The token carries `sub = str(user.id)`, `exp` from a timezone-aware UTC `datetime` and the session number (Ending sessions). Nothing else the server must trust (no role claim).
- Decoding passes `algorithms=[...]` as an explicit list. An invalid, expired or `sub`-less token, or a user that no longer exists or is blocked, is 401 with `WWW-Authenticate: Bearer`.
- Admin and role checks load the user from the database on each request and read the stored flag or role, so a role change applies on the next request, not when the token expires. No token → 401, authenticated without the role → 403.
- A role that may complete a named transition is a domain rule: the entity method takes the typed actor (domain model). The route guard is the second, separate question (who may call the endpoint at all).
- Login and registration are rate-limited by address and by account where architecture §1 «Решения по безопасности» puts it (the app or the proxy in front); the app's limit counts in Redis by `redis/SKILL.md` → Counters and `redis/references/python.md`, because each replica has its own memory, unless §1 «Решения по NFR» says «одна реплика», and answers the contract's 429 with `Retry-After`. The SRS names the limit (its security checklist, «Rate limiting / abuse resistance»).
- Registration takes the password rule the SRS states — a minimum length and a check against known breached passwords, not composition rules — and, when the SRS says so, leaves the account unconfirmed until the emailed link is followed.
- Duplicate registration: rely on the unique constraint on email as the last line and map its violation to the contract's 409 error; a pre-check only makes the common case cheaper.
- 401 / 403 / 409 bodies follow the contract: problem+json per `documentation/api/openapi.yaml`, or the repo's existing error format when there is no spec.

## Ending sessions

A token is valid by its signature until `exp`, so by itself it outlives a sign-out, a password change and a block.

- **One number ends every session.** The user's row holds a session number (`session_number`, `db-schema-design/references/sensitive-data.md`). A changed or reset password, a block and «sign out everywhere» raise it in the same `UPDATE` that makes the change. The token carries the number, and `get_current_user`, which reads the row on every request anyway, answers 401 when the two differ or the token has none. Unblocking does not revive old tokens. The schema has no such column → name it in the report as a missing decision; do not drop the rule.
- **A new token carries the number that was checked, never one read again.** Login takes it from the same read as the password hash it verified; a refresh takes it from the token it was given, after comparing it with the row. Read again just before issuing, a number raised in between gives a live token to the very session that was ended. The device that changed the password stays signed in with a new access token and, where §1 has one, a new refresh token, both carrying the number its `UPDATE … RETURNING` gave back.
- **A refresh token**, where §1 has one, is compared in the same way and keeps the end set at login: a refresh does not move it. Kept in the database, it is one row per sign-in whose hash is replaced by a single `UPDATE … WHERE id = … AND token_hash = <the one presented>`; no row changed → 401. The client therefore sends one refresh at a time for all its tabs (`navigator.locks` in a browser; it needs HTTPS or localhost), and the requests that wait for it repeat with the new token: of two refreshes at once the second presents a replaced token and gets 401, and a live session looks ended. Inserting a row per token lets a rotation slip a live one past a sign-out running beside it. In a cookie it is a session cookie: `SKILL.md` → Auth and configuration.
- **«Sign out» on this device** ends only what the server holds for it: the refresh token's row is deleted by the sign-in's id, the client forgets the rest. An access token already issued works until `exp` — nothing on the server ends that one alone — so its lifetime is short, and the report does not claim more. A requirement that it stop at once is a decision for architecture §1: server-side sessions, or raising the number, which signs out every device.
- **Tests**, through HTTP: after each of the three events the old access and refresh tokens are 401, after unblocking too. The race is held open, not left to luck: the refresh is stopped right after its first read of the user's row (a repository that waits), the login with the old password — in a `PasswordHasher` that waits; the number is raised, the request goes on, and the token it gives is 401 on the next request. A wait placed later, in the `TokenIssuer`, passes with the second read in the code. With a stored refresh token, a rotation and a sign-out at once leave no row.
