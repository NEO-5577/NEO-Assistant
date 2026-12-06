# NEO-Assistant
NEO Personal and Family AI Assistant


## Automated verification
GitHub Actions workflow `.github/workflows/neo-rc5-ci.yml` extracts RC5, runs backend tests, analyzes and tests the Flutter client, and builds a debug Android APK artifact.


## RC5 authentication networking repair

Authentication HTTP requests are bounded by a 15-second timeout and return an Arabic connection error instead of remaining in an indefinite loading state. Token refresh is also bounded. A physical-device release must set `NEO_API_BASE_URL` to the deployed HTTPS API endpoint; the default `10.0.2.2` address is emulator-only. Registration additionally requires the production database, Redis rate-limit service, JWT secret, and configured SMTP delivery.
