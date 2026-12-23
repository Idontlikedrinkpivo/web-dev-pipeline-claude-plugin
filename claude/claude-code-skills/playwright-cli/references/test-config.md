# Playwright Test config essentials

Reuse the existing `playwright.config.ts`. When creating one for a new E2E suite, write it ready for the pipeline's
parallel stands (`ui-test-cases` → `references/parallel-stands.md`): tests on one stand share its database and
users, so a stand gets one worker; speed comes from more stands, each running its own share of the files at its own
address.

```typescript
import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',                // the project's E2E folder; the user test suite lives here (ui-test-cases)
  fullyParallel: false,            // tests in one file may build on each other's data
  workers: 1,                      // one worker per stand: two on one database break each other's counts
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://127.0.0.1:<port>', // the test stand's address from docker-compose.test.yml; each stand passes its own
    trace: 'on-first-retry',
  },
  // No webServer: the stand (database, API, front) is started by the project's verify skill or
  // scripts/e2e-stands.sh, each copy on its own ports; a webServer here would start a second app on a fixed port.
  // One project per engine the promised browsers need (Browsers below); a run names its own with --project.
  projects: [
    { name: 'setup', testMatch: /.*\.setup\.ts/ },
    { name: 'chromium', use: { ...devices['Desktop Chrome'], storageState: 'playwright/.auth/user.json' }, dependencies: ['setup'] },
    { name: 'firefox', use: { ...devices['Desktop Firefox'], storageState: 'playwright/.auth/user.json' }, dependencies: ['setup'] },
    { name: 'webkit', use: { ...devices['Desktop Safari'], storageState: 'playwright/.auth/user.json' }, dependencies: ['setup'] },
  ],
})
```

- The default address is the test stand's, never the dev server's (`localhost:3000`, `5173`): a run that forgot the variable
  would otherwise check another copy of the application. Before the stands exist, write the port the architecture gives the
  test stand. A stand passes `E2E_BASE_URL` (and `E2E_API_URL` when a test seeds through
  the API), never an edited config. A project whose config already reads another variable keeps it and names it in
  the verify skill.
- Log in once in `e2e/auth.setup.ts`, save `page.context().storageState({ path })`; add `playwright/.auth` to `.gitignore`. A setup project (rather than `globalSetup`) shows up in the HTML report, records traces, and can use fixtures. Several roles: one setup test and one state file per role (`playwright/.auth/<role>.json`).
- Navigate with relative paths (`page.goto('/')`) so `baseURL` controls the target.
- Web-first assertions only (`await expect(locator).toBeVisible()`); no `waitForTimeout`, no `networkidle`.
- In CI the suite is split by shards (`--shard=<i>/<N>`), each shard with its own stand — the same one-worker rule
  (`ui-test-cases` → `references/parallel-stands.md` → In CI).

## Browsers

The browsers the product promises are in the browsers row of the architecture's §1 «Решения по NFR» (from the SRS
«Поддерживаемые браузеры»). Playwright runs engines, not every browser, so each promised browser is tested on its
engine:

| Promised | Project and engine | In the report |
|---|---|---|
| Chrome, Edge, Яндекс Браузер, Opera and others built on Chromium | `chromium` | Chrome |
| Firefox | `firefox` | Firefox |
| Safari | `webkit` | Safari |

**What an engine does not prove.** These are «проверить вручную», each named with the device or the version, never
passed by the engine's run:

- an old version: Playwright carries the engine's newest build, so «Safari 16», or the oldest versions the row
  promises, are held by the build target (`frontend` → Browser support), not by the tests;
- a phone, Safari on an iPhone first of all: `devices['iPhone …']` changes the window size, touch and the user
  agent, the engine stays the desktop one;
- a browser inside another app (a messenger's window, WebView), and what a vendor adds to the engine: Яндекс
  Браузер's protection and translation, corporate builds, crypto plug-ins. Safari itself differs from Playwright's
  WebKit as well, most of all in media.

**The config describes every promised engine; the command picks.**

- One project per engine, as above, and none that nothing promises. A config that lacks one gets that project, with
  the `use` options and `dependencies` its neighbour has; the rest of the file stays as it is. A project under
  another name (`Desktop Chrome`) keeps it, and the commands use it.
- A run names its projects: `npx playwright test --project=webkit --grep "TC-7\b"`. A bare `npx playwright test`
  runs every project, so the suite takes as many times longer as there are engines, and fails where one is not
  installed.
- `setup` comes along by itself through `dependencies`, also with `--grep` and `--shard`. It signs in once in
  Chromium, and the saved cookies and `localStorage` serve every engine. With no Chromium among the projects give it
  the engine there is: `{ name: 'setup', testMatch: /.*\.setup\.ts/, use: { browserName: 'webkit' } }` — otherwise
  it asks for a Chromium nobody installed.
- Install the engines the run takes, and Chromium for `setup`: `npx playwright install chromium webkit` (on Linux
  add `--with-deps`). An engine that will not install (no build for this system, no network): its rows are
  «⏭ не автоматизирован: движок <имя> не поставился — <причина>», the report's list of browsers says «не проверен: <причина>» of
  it, and the run goes on in the others — a green answer for a browser nobody started would be a lie.
- The first time an engine is used, run one case behind the sign-in in it before the rest. Engines keep cookies by
  rules of their own (a `Secure` cookie over plain `http://`), and then every case fails for that one cause, which
  is the stand's and not the cases'.
- The script `test:e2e` is `playwright test --project=chromium` — the first promised engine when Chromium is not
  one. It serves development and CI, where the answer has to come soon; in which browsers the acceptance goes is the
  user's choice before the run (`ui-test-cases` → `references/which-browsers.md`). Another engine is run by the
  `npx` command, not through the script: `npm run test:e2e -- --project=webkit` adds WebKit to Chromium.
- Two browsers never share data: the second would find what the first created or deleted. Each gets a stand of its
  own, or the data are reset between them (`ui-test-cases` → `references/parallel-stands.md` → Several browsers).

## Sign-in

```typescript
// e2e/auth.setup.ts
import { test as setup, expect } from '@playwright/test'

const authFile = 'playwright/.auth/user.json'

setup('authenticate', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel('Email').fill(process.env.E2E_USER!)
  await page.getByLabel('Password').fill(process.env.E2E_PASSWORD!)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('button', { name: 'Account' })).toBeVisible()
  await page.context().storageState({ path: authFile })
})
```
