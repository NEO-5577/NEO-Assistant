# NEO-Assistant
NEO Personal and Family AI Assistant


## Automated verification
GitHub Actions workflow `.github/workflows/neo-rc5-ci.yml` extracts RC5, runs backend tests, analyzes and tests the Flutter client, and builds a debug Android APK artifact.


## RC5 authentication networking repair

Authentication HTTP requests are bounded by a 15-second timeout and return an Arabic connection error instead of remaining in an indefinite loading state. Token refresh is also bounded. A physical-device release must set `NEO_API_BASE_URL` to the deployed HTTPS API endpoint; the default `10.0.2.2` address is emulator-only. Registration additionally requires the production database, Redis rate-limit service, JWT secret, and configured SMTP delivery.

## Free Render deployment (RC5)

The API is deployed on Render's free web-service plan:
- API: https://neo-rc5-api.onrender.com
- Health: https://neo-rc5-api.onrender.com/health
- Readiness (database-backed): https://neo-rc5-api.onrender.com/ready
- API base for the Android client: https://neo-rc5-api.onrender.com/api/v1/

The free PostgreSQL database and Key Value instance are in Frankfurt. The free PostgreSQL instance is temporary and expires on 2027-01-05 unless upgraded; do not use this temporary free database as the sole long-term store for important family data.

### Registration email setup still required

Registration intentionally requires email verification. Render free services restrict common SMTP ports, so RC5 now supports Resend's HTTPS email API as well as SMTP. To enable registration, configure these service environment variables in Render:
- `NEO_SMTP_FROM_EMAIL`: a sender address on a domain verified with Resend
- `NEO_RESEND_API_KEY`: a Resend API key (keep it secret; never commit it)

Until these are set, registration returns `email_delivery_not_configured`. Email verification is not bypassed.

### Android build

The GitHub Actions Android build now defaults to the deployed HTTPS API URL. The build produces an ARM64 debug APK artifact; it is not a signed Play Store release. Installability and sign-in still require a real-device test.
