# NEO RC5 — Full Source and Release Readiness Audit
Date: 2026-12-06
Repository: https://github.com/NEO-5577/NEO-Assistant
Audited main source revision: 617795856a27e334bd8ae8ad135d783bfcaada13
Follow-up CI/repair commits: 0275fdb02b2556f819cb7332bbedab813a502444, 73b2444e22be33dc172ac681fdffa44e80544e3f, 38f63fb95f97eccf16e911c072f6914f45dcdb55

## Executive finding

NEO RC5 is a substantial source-code candidate with a FastAPI backend, Flutter client, PostgreSQL/Alembic data layer, Redis-backed authentication rate limits, family-sharing workflows, personal productivity features, conversation storage, a notification worker, and a configurable AI adapter. It is **not a deployed or production-ready application**. The current release blocker is infrastructure/configuration, not merely the login form: the Android build defaults to an emulator-only API address, no public production API endpoint is present in the repository, and registration requires a functioning SMTP service.

## Scope actually inspected

- Downloaded the latest GitHub Actions source-audit artifact produced from the RC5 archive after the repository repair script ran.
- Extracted and inventoried 126 non-cache source/documentation files.
- Inspected backend routes, schemas, services, security dependencies, settings, migrations, Docker Compose, worker, test suite, Flutter app shell, API clients, session storage, and CI/repair scripts.
- Verified the 11-step Alembic migration chain is linear in the source.
- Ran backend compilation and tests locally: `python -m compileall -q app alembic tests` and `python -m pytest -q` — **31 passed**.
- Retrieved the actual Actions run summary: backend and mobile jobs succeeded; Flutter package resolution, analyze, test, and debug APK build steps completed successfully in GitHub Actions.
- Downloaded the generated APK and checked its ZIP/package structure. It is a valid APK archive with no corrupt ZIP member. Its uncompressed APK size is approximately 156 MB and it contains arm64-v8a, armeabi-v7a, and x86_64 native libraries. This is not proof of installation on a physical device.

## Confirmed release blockers

### P0 — Mobile API endpoint is not production-configured
`NEO_API_BASE_URL` defaults to `http://10.0.2.2:8000/api/v1/`, which is the Android emulator host alias. It does not point a physical phone to a public API. The CI build previously supplied no `--dart-define`, so its APK inherited that emulator-only default. The repository contains no deployed production API URL or deployment record.

**Effect:** On a physical phone, authentication and API-backed features cannot work until the backend is deployed and the APK is built with its HTTPS base URL.

### P0 — Registration depends on real email delivery
The registration route returns 503 when SMTP is not configured and sends a verification message before committing the account. The committed `.env.example` has empty SMTP fields. Login also rejects unverified accounts.

**Effect:** Account creation and verification cannot complete without a working SMTP provider and tested credentials.

### P0 — No production backend deployment
The repository has Docker Compose definitions for PostgreSQL, Redis, migrations, role provisioning, API, and worker, but no deployed service URL, production database, Redis instance, or live deployment evidence.

**Effect:** Passing source tests cannot provide a reachable API for the mobile app.

### P1 — APK build was unnecessarily large
The previous CI workflow built a multi-ABI universal debug APK. The inspected APK was about 156 MB uncompressed and included three ABIs. The user's Android device is an ARM-based Android handset; an ARM64-targeted build is the appropriate smaller test artifact, subject to device ABI confirmation.

### P1 — Several mobile requests lacked network timeouts
Authentication calls were bounded, but family and productivity API calls could wait indefinitely on a stalled network, leaving loading states active.

**Correction committed:** repair script now applies 15-second timeouts to family and productivity HTTP requests.

### P1 — Release version metadata was inconsistent
The archived source described RC5 while backend root/OpenAPI metadata still reported RC4, the health route reported RC3, and the mobile README reported RC3.

**Correction committed:** repair script aligns those generated source markers to RC5.

## Functionality and implementation gaps

- **AI:** the OpenAI-compatible adapter exists, but without `NEO_AI_API_KEY` and `NEO_AI_MODEL` the service deliberately uses a setup placeholder response. This is not an active AI assistant until a provider is configured and tested.
- **Automatic memory learning:** personal-memory CRUD and a learning-enabled preference exist, but chat processing does not automatically extract or save memories from conversations. The current memory creation service is manual/API-driven. The Flutter screens do not expose memory review, pause/resume, or deletion controls.
- **Family:** family spaces, invitations, sharing and shopping-list backend routes exist. The current Flutter client exposes only a subset of family workflows; the family API client does not implement every backend sharing/shopping endpoint.
- **Notifications:** the database queue, worker and in-app inbox records exist. The dispatcher raises `NotImplementedError` until a provider adapter is supplied. FCM/APNs device registration and real push delivery are not implemented.
- **Voice:** no complete voice capture/transcription/speech output implementation or mobile voice UI was found in the inspected client.
- **OAuth:** Google Calendar/Gmail and external OAuth connection/token lifecycle are not implemented.
- **Decision engine:** backend scaffolding exists, but no matching end-user mobile workflow was found in the current shell.
- **Memory/family privacy:** database RLS policies and role separation are designed in migrations and SQL functions, but must still be tested on a real PostgreSQL instance with separate runtime roles and adversarial multi-user tests.

## Database and deployment risks

- The 11 migrations form a linear clean-install chain.
- The documentation explicitly warns that this chain must not be replayed against an older NEO database. Existing installations require inspection of `alembic_version` and a forward-only reconciliation migration.
- RLS, invitation acceptance, password reset functions, worker claims and role grants have static tests, but no live PostgreSQL/RLS adversarial test was performed.
- Docker, PostgreSQL, SMTP and Redis were not available in the inspection runtime. No live Compose startup, migration, backup/restore, worker recovery, or email-delivery test is claimed.
- Production secrets must be generated and stored in the deployment provider, never committed to Git.

## Test coverage reality

- Backend suite: 31 passing tests; substantial static/contract coverage, but not a substitute for real PostgreSQL integration or security tests.
- Flutter CI: analyze and test passed. The checked-in test file is a small theme smoke test; there are no meaningful automated auth, session-refresh, network failure, family API, or screen-flow integration tests.
- APK: generated and archive integrity checked. No physical-device installation, registration, login, or end-to-end runtime test has been performed.
- No signed production/release APK or iOS build has been produced.

## Repository actions taken

1. Updated CI to build an ARM64-only debug APK rather than bundling three ABIs.
2. Added APK archive integrity verification before artifact upload.
3. Added an optional manual-workflow input for a deployed HTTPS API base URL; if omitted, the build is explicitly emulator-default and is not a physical-device production build.
4. Extended the RC5 repair script to apply 15-second timeouts to family/productivity API calls.
5. Extended the repair script to align backend, health, package, and mobile documentation version markers to RC5.

These changes are source/CI corrections, not a claim that hosting, SMTP, AI, push, or device QA have been completed.

## Required path to a genuinely working phone build

1. Deploy the backend and PostgreSQL/Redis services using the documented separate roles and real secrets.
2. Apply migrations only to a fresh database, or create a forward-only upgrade after inspecting any existing database.
3. Configure SMTP and complete real registration, email verification, login, refresh, logout and password-reset tests.
4. Configure the AI provider if conversational AI is expected to answer beyond the setup placeholder.
5. Dispatch the updated CI workflow with the deployed HTTPS API base URL to produce an ARM64 APK configured for the phone.
6. Install that exact APK on the physical handset and test registration, login, session restoration, chat, tasks, calendar and family workflows.
7. Complete PostgreSQL RLS adversarial tests, backup/restore, monitoring, dependency/secret scanning, penetration testing, privacy/legal review and store-release signing.
8. Implement and test automatic memory learning with explicit user controls, voice, full family features, and FCM/APNs before describing those as delivered features.

## Final status

**Source candidate: verified to the extent described above. Backend unit/static suite: passing. GitHub CI: passing at the inspected run. Physical-device product: not yet verified. Production deployment: not present. Release certification: not approved.**

The single biggest remaining blocker for the current login problem is a reachable deployed HTTPS API URL plus configured production database and SMTP. A code-only APK rebuild cannot replace those services.
