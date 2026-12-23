# Common screen states — the cases

Read by the `plan` writer when it writes the unit that builds the common states, by that unit's executor before its
code, and by the reviewer of its diff. The states themselves — texts, frames, what stays on the screen — are the
`общий обработчик` rows of the screen specs and the register's «Общие состояния»; this file is the list of situations
that one handler meets. It exists because the handler is written once and every screen inherits its gaps: one unit
that built it came back from its first review with five blocking findings, none of
them a wrong text — each was a situation nobody had listed.

Every row below becomes one test scenario of that unit, with the outcome the specs give it. A row that cannot happen
in this product stays in the scenarios as «не бывает: <причина>», so the review sees it was considered. An outcome no
spec states is a question for the specs' owner (`open-questions.md`), not a choice of the executor.

| № | Situation | What has to hold |
|---|---|---|
| 1 | No network at all: the browser reports offline | the «нет сети» state shows. A query library may pause requests while offline and then no error ever reaches the handler — TanStack Query's default `networkMode` does; check the installed version |
| 2 | The request was sent and no answer came | the same state as 1, the data already loaded stays visible |
| 3 | The network is back | the state goes away by itself or by «Повторить», as the spec says; the screen's data is loaded again |
| 4 | The page's own code did not load (a lazy chunk: offline, or a new release replaced the files) | a designed state with a reload action, never the router's default error page or a blank screen |
| 5 | A screen throws while rendering | the same boundary as 4; the header and navigation stay |
| 6 | The server error of a page load (`5xx`) | the content is replaced, the header stays, «Повторить» is there |
| 7 | «Повторить» | requests again only what this screen needs — not every query in the cache: visited screens and old search terms are still there |
| 8 | The user leaves the screen with an error | the next screen opens on its own; the error is neither shown there nor waiting on return after the data has loaded |
| 9 | Two requests, one failed and one succeeded, in either order | the success of one does not erase the error of the other |
| 10 | An error arrives while the screen already shows data (a refetch, polling, a changed filter) | the outcome the spec names is visible; old data alone, as if nothing had happened, is a defect |
| 11 | The session ended (`401`) with several requests in flight | one transition to the login with one reason; the later `401`s change nothing. With a refresh token there is one refresh at a time for all the tabs, the requests wait for it and repeat, and the transition comes only when it is refused |
| 12 | `401` before any successful sign-in | the login without «сессия закончилась» |
| 13 | A `4xx` the handler does not know (`403`, `404`, `422`) | not shown as a server error; a screen that has its own row for the code gets it and the handler stays silent |
| 14 | Too many requests or temporarily unavailable (`429`, `503` with `Retry-After`) | the message; nothing repeats by itself before the time given |
| 15 | A write failed (`5xx`, no answer) | what the user typed stays, the action can be pressed again, nothing is sent twice by itself. Where the operation takes an `Idempotency-Key`, the second press carries the same key — a new one is made only after the data changed or the action succeeded: with a new key on every press the server sees a second payment |
| 16 | Two messages at once | one is shown, by the order of precedence the specs give |
| 17 | The state appears and goes | it is announced (`role="alert"` or `role="status"`), focus goes where the spec says and is never left on a removed element |
| 18 | The outcome is unknown (`OUTCOME_UNKNOWN` in the contract) | no «Повторить»: the message says that the action may have been done, and leads to where its result shows (the `GET` the operation's description names) |
| 19 | A response carries a status or another closed-set value this build does not know (a tab opened before the release) | the screen and the other rows stay; the item shows one neutral text shared by all screens, with no action that depends on the value; it is never shown as a known one |

Test the situations through the app's real query client and router with only the network stubbed: 1, 4, 7, 8 and 9
live in how those parts are wired together and stay green in a test of one component.
