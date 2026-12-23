# Security auditor packet and report

Read in Steps 3 and 4. `security-auditor` gets one area (or the
application-wide lenses, or the findings to verify) and no conversation
history: what is not in the packet does not exist for it. Paste excerpts;
hand over large files — scanner output, the access matrix — as paths.

## The packet

```
You audit the security of one part of a web application. You read and run
read-only commands; you change nothing.

MODE            area | app-wide | verify
REPO ROOT       <absolute path>
AREA            <area name and its code folders from the project map,
                 or: app-wide, or: verify>

ACCESS MATRIX   <path to the matrix file; your rows: operationIds>
  Each row: operation, method and path, security scheme, who may call it,
  whose data it touches. It is what the code must enforce.

RULES ON RIGHTS <pasted: the SRS BR rows and use-case actors that say who
                 may do what in this area>
SECURITY NFR    <pasted: the SRS security NFR rows>
DECISIONS       <pasted: the architecture's security decisions table,
                 accepted risks, the decisions log's security lines, and
                 where authentication is wired. A finding these already
                 settle is reported with «Против решения», not as a defect>
SENSITIVE DATA  <the schema's sensitive columns and owner columns, or: none>
SCANNER FINDINGS <app-wide and verify only: paths to osv.json, gitleaks.json,
                 semgrep.json, or the findings to verify, pasted>

DETAILS FILE    <absolute path, this dispatch's own, its folder made before the dispatch: $(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/security/details-<area | app-wide | verify>.md —
                 optional, for traces and long evidence beyond the report's fields>

LENSES          <the list below for the mode>
SEVERITY        P0 / P1 / P2 / P3 as defined below
```

### Lenses — `MODE area`

Follow every operation of the area from its route to the data and back.

1. **Authentication** — the operation is behind the scheme the contract
   declares; no route registered outside the auth hook.
2. **Access** — the role check the matrix row demands happens before the
   effect, on the server, not only in the client.
3. **Other users' data (IDOR)** — every id from the path, query or body is
   checked against the caller: the query is scoped to the owner, or the
   ownership is checked before reading or writing. List and search
   operations filter by the caller where the rule says «только свои».
4. **Input** — parsed and validated at the boundary against the contract's
   schema; lengths, enums and formats enforced; no unvalidated value
   reaches a query, a file path, a shell, a template, or an outbound URL
   (SSRF). A write stores only fields the contract lets the caller set: a
   body spread into an insert or an update, or an owner, role, status or
   price accepted from the client, is a finding (mass assignment).
5. **Output** — the response carries the contract's fields and no more: no
   password hashes, tokens, other users' personal data, internal ids the
   contract does not show.
6. **Errors** — no stack trace, SQL text or internal path in a response;
   a «not yours» answer does not reveal that the object exists when the
   contract says it should not.
7. **Business rules with security weight** — limits, states and races the
   SRS names (a double booking, a cancel after start) enforced in one
   transaction where the architecture says so.

### Lenses — `MODE app-wide`

Authentication wiring and token or session validation; a token or session
that outlives a password change, a block or «sign out everywhere»; cookie flags
(`HttpOnly`, `Secure`, `SameSite`); CSRF where cookies authenticate; CORS
origins; security headers; rate limits the NFRs name; configuration
defaults (debug off in prod, no default secrets, fail-fast on a missing
variable); logging without secrets or personal data; file upload limits
and types. Accounts: passwords hashed with Argon2id or bcrypt, never a
plain digest; login, registration and password reset limited against
brute force; the SRS's password rule and email confirmation enforced on
the server. The frontend: no user text reaches `dangerouslySetInnerHTML`
(or `innerHTML`, `v-html`) unsanitized, no link built from it without a
scheme check; no secret in a `VITE_*` / `NEXT_PUBLIC_*` variable or
anywhere in the built bundle; no session token in `localStorage` or
`sessionStorage`. Then triage every scanner finding: real or not, reachable or
not, with the reason.

### `MODE verify`

You get P0 and P1 findings someone else wrote. For each, try to
**disprove** it: find the middleware, the scoped query, the validation, the
unreachable path that makes it false. Keep it only when you cannot; when
you keep it, sharpen the exploit request. Do not add new findings.

### Severity

The one copy of the scale; `SKILL.md` → Severity points here.

| | Meaning | Example |
|---|---|---|
| **P0** | exploitable from outside with no special access, data or accounts at stake | an operation returns any user's bookings by id; a live secret in the repo or its history; SQL injection |
| **P1** | exploitable by a signed-in user beyond their role, or a declared security requirement not met | a resident can cancel another resident's booking; no rate limit where an NFR demands one; a known CVE reachable from the app's code |
| **P2** | weakens defence, not exploitable alone | verbose errors with stack traces; a missing security header; a CVE in a dev-only dependency |
| **P3** | hygiene | an outdated but unaffected dependency; a TODO about auth in a comment |

## The report

Last message, exactly these fields, in Russian prose:

```
STATUS          DONE | BLOCKED
OPERATIONS      <every operationId traced, or the checks done for app-wide>
FINDINGS
  F<n> · P<0-3> · <lens> · <file:line>
    Что: <one sentence>
    Как воспользоваться: <the concrete request or step>
    Нарушает: <BR-/NFR- id, matrix row, or OWASP category>
    Исправление: <in words>
    Против решения: <the SRS / architecture / decisions-log line it goes
                    against, quoted with its id — or: нет>
DISPROVED       <verify only: F-id — why>
NOT CHECKED     <what could not be read or run, and why — or: none>
DETAILS         <the DETAILS FILE path if you wrote it, or: none>
```

`BLOCKED` means the code cannot be found where the project map says or the
matrix row contradicts the code in a way only the documents can settle.
