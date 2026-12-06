from pathlib import Path
root = Path("source/NEO_V1_Consolidated_Repair_RC4")
# FastAPI 0.1xx may expose included routers as internal router objects;
# OpenAPI is the stable public route registry.
p = root / "backend/tests/test_consolidation.py"
s = p.read_text()
old = 'paths={route.path for route in app.routes}'
new = 'paths=set(app.openapi()["paths"])'
if old not in s:
    raise SystemExit("Expected FastAPI route assertion not found; refusing silent patch")
p.write_text(s.replace(old, new))

mobile = root / "mobile"
p = mobile / "lib/features/chat/neo_chat_screen.dart"
s = p.read_text().replace("Alignment.centerStart", "AlignmentDirectional.centerStart").replace("Alignment.centerEnd", "AlignmentDirectional.centerEnd")
p.write_text(s)

p = mobile / "lib/theme/neo_theme.dart"
s = p.read_text()
if "cardTheme: CardTheme(" not in s:
    raise SystemExit("Expected CardTheme declaration not found")
p.write_text(s.replace("cardTheme: CardTheme(", "cardTheme: CardThemeData("))

p = mobile / "lib/main.dart"
s = p.read_text()
start = s.find("  Widget _simple(")
if start >= 0:
    end = s.find("\n\n  Widget _settings()", start)
    if end < 0:
        raise SystemExit("Could not safely locate end of unused _simple method")
    s = s[:start] + s[end+2:]
p.write_text(s)

test_dir = mobile / "test"
test_dir.mkdir(parents=True, exist_ok=True)
(test_dir / "widget_test.dart").write_text("""import 'package:flutter_test/flutter_test.dart';
import 'package:neo_mobile/theme/neo_theme.dart';

void main() {
  test('NEO dark theme exposes the expected brand colors', () {
    final theme = NeoTheme.dark();
    expect(theme.useMaterial3, isTrue);
    expect(theme.colorScheme.primary, NeoTheme.gold);
    expect(theme.colorScheme.secondary, NeoTheme.cyan);
  });
}
""")
print("Applied compatibility and smoke-test repairs.")


# Prevent authentication requests from leaving the UI in an endless loading state.
# A production build must pass --dart-define=NEO_API_BASE_URL=https://<deployed-api>/api/v1/.
api_file = mobile / "lib/core/api/neo_auth_api.dart"
api_file.write_text(r'''import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import '../session/neo_session_store.dart';

class NeoAuthApi {
  final NeoSessionStore session;
  final http.Client _client;
  NeoAuthApi({required this.session, http.Client? client}) : _client = client ?? http.Client();

  Uri _uri(String path) {
    final base = Uri.parse(NeoSessionStore.apiBaseUrl);
    if (!base.hasScheme || !base.hasAuthority || !{'http', 'https'}.contains(base.scheme)) {
      throw Exception('عنوان خادم نيو غير مضبوط. يلزم إعداد NEO_API_BASE_URL.');
    }
    return base.resolve(path);
  }

  Future<http.Response> _post(String path, Map<String, dynamic> payload) async {
    try {
      return await _client.post(
        _uri(path),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode(payload),
      ).timeout(const Duration(seconds: 15));
    } on TimeoutException {
      throw Exception('انتهت مهلة الاتصال بخادم نيو. تحقق من اتصال الإنترنت وعنوان الخادم ثم أعد المحاولة.');
    } on SocketException {
      throw Exception('تعذر الوصول إلى خادم نيو. عنوان 10.0.2.2 مخصص للمحاكي؛ يلزم عنوان خادم متاح للهاتف.');
    } on http.ClientException {
      throw Exception('تعذر إنشاء اتصال آمن بخادم نيو. تحقق من عنوان API وإعدادات الشبكة.');
    }
  }

  Future<Map<String, dynamic>> register({required String name, required String email, required String password}) async =>
      _decode(await _post('auth/register', {'display_name': name, 'email': email, 'password': password, 'preferred_language': 'ar'}));

  Future<void> verifyEmail(String token) async => _decode(await _post('auth/verify-email', {'token': token}));
  Future<void> resendVerification(String email) async => _decode(await _post('auth/resend-verification', {'email': email}));
  Future<void> requestPasswordReset(String email) async => _decode(await _post('auth/password-reset/request', {'email': email}));
  Future<void> confirmPasswordReset({required String token, required String newPassword}) async =>
      _decode(await _post('auth/password-reset/confirm', {'token': token, 'new_password': newPassword}));

  Future<void> login({required String email, required String password}) async {
    final data = _decode(await _post('auth/login', {'email': email, 'password': password}));
    await session.saveTokens(data['access_token'] as String, data['refresh_token'] as String);
  }

  Future<void> logout() async {
    final refresh = await session.readRefreshToken();
    if (refresh != null) {
      try { await _post('auth/logout', {'refresh_token': refresh}); } catch (_) {}
    }
    await session.clear();
  }

  Map<String, dynamic> _decode(http.Response response) {
    dynamic decoded;
    try { decoded = jsonDecode(response.body); } catch (_) { decoded = <String, dynamic>{}; }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail = decoded is Map ? (decoded['detail'] ?? 'Request failed') : 'Request failed';
      throw Exception('$detail');
    }
    return decoded is Map<String, dynamic> ? decoded : <String, dynamic>{};
  }
}
''')

# Bound token refresh too, so app startup cannot wait forever on a stale session.
session_file = mobile / "lib/core/session/neo_session_store.dart"
s = session_file.read_text()
old = "body: jsonEncode({'refresh_token': refresh}));"
new = "body: jsonEncode({'refresh_token': refresh})).timeout(const Duration(seconds: 10));"
if old not in s:
    raise SystemExit("Expected session refresh request not found; refusing silent patch")
session_file.write_text(s.replace(old, new))

# Never call setState after the auth screen has been disposed.
p = mobile / "lib/main.dart"
s = p.read_text()
old = """    } catch (e) {
      setState(() => _error = e.toString().replaceFirst('Exception: ', ''));
    } finally {"""
new = """    } catch (e) {
      if (mounted) setState(() => _error = e.toString().replaceFirst('Exception: ', ''));
    } finally {"""
if old not in s:
    raise SystemExit("Expected auth submit error handler not found; refusing silent patch")
s = s.replace(old, new)
p.write_text(s)
print("Applied bounded authentication networking and safe error handling.")

# Align runtime and package metadata with the audited RC5 release candidate.
version_files = {
    root / "backend/app/main.py": [('1.0.0-rc4', '1.0.0-rc5')],
    root / "backend/app/api/routes/health.py": [('1.0.0-rc3', '1.0.0-rc5')],
    root / "backend/pyproject.toml": [('version="1.0.0rc4"', 'version="1.0.0rc5"')],
    root / "mobile/README.md": [('# NEO Mobile RC3', '# NEO Mobile RC5')],
}
for path, replacements in version_files.items():
    content = path.read_text()
    for old, new in replacements:
        if old not in content:
            raise SystemExit(f"Expected RC version marker not found in {path}: {old}")
        content = content.replace(old, new)
    path.write_text(content)
print("Aligned API, health, package, and mobile documentation versions to RC5.")

# Bound all authenticated mobile API requests so feature screens cannot spin forever.
productivity_api = mobile / "lib/core/api/neo_productivity_api.dart"
s = productivity_api.read_text()
for old, new in [
    ("await _client.get(uri, headers: headers);", "await _client.get(uri, headers: headers).timeout(const Duration(seconds: 15));"),
    ("await _client.post(uri, headers: headers, body: jsonEncode(body ?? {}));", "await _client.post(uri, headers: headers, body: jsonEncode(body ?? {})).timeout(const Duration(seconds: 15));"),
    ("await _client.patch(uri, headers: headers, body: jsonEncode(body ?? {}));", "await _client.patch(uri, headers: headers, body: jsonEncode(body ?? {})).timeout(const Duration(seconds: 15));"),
    ("await _client.delete(uri, headers: headers);", "await _client.delete(uri, headers: headers).timeout(const Duration(seconds: 15));"),
]:
    if old not in s:
        raise SystemExit(f"Expected productivity API request not found: {old}")
    s = s.replace(old, new)
productivity_api.write_text(s)

family_api = mobile / "lib/core/api/neo_family_api.dart"
s = family_api.read_text()
for old, new in [
    ("await _client.get(uri, headers: headers);", "await _client.get(uri, headers: headers).timeout(const Duration(seconds: 15));"),
    ("await _client.post(uri, headers: headers, body: jsonEncode(body ?? {}));", "await _client.post(uri, headers: headers, body: jsonEncode(body ?? {})).timeout(const Duration(seconds: 15));"),
]:
    if old not in s:
        raise SystemExit(f"Expected family API request not found: {old}")
    s = s.replace(old, new)
family_api.write_text(s)
print("Applied 15-second network bounds to productivity and family API requests.")

# Keep the regression test aligned with the corrected RC5 runtime metadata.
test_file = root / "backend/tests/test_consolidation.py"
s = test_file.read_text()
old = """def test_app_release_metadata_is_rc4():
    source = (ROOT / "app/main.py").read_text()
    project = (ROOT / "pyproject.toml").read_text()
    assert 'version="1.0.0-rc4"' in source
    assert '"release":"1.0.0-rc4"' in source
    assert 'version="1.0.0rc4"' in project
"""
new = """def test_app_release_metadata_is_rc5():
    source = (ROOT / "app/main.py").read_text()
    project = (ROOT / "pyproject.toml").read_text()
    health = (ROOT / "app/api/routes/health.py").read_text()
    assert 'version="1.0.0-rc5"' in source
    assert '"release":"1.0.0-rc5"' in source
    assert 'version="1.0.0rc5"' in project
    assert '"version": "1.0.0-rc5"' in health
"""
if old not in s:
    raise SystemExit("Expected RC4 release metadata regression test not found")
test_file.write_text(s.replace(old, new))
print("Updated release metadata regression test to RC5.")

# Support transactional email over HTTPS (Resend) for hosts that restrict SMTP egress.
# SMTP remains available for providers that permit it.
config_file = root / "backend/app/core/config.py"
config_text = config_file.read_text()
if "resend_api_key:" not in config_text:
    anchor = "    smtp_from_email: str | None = None\n"
    if anchor not in config_text:
        raise SystemExit("Cannot safely add Resend configuration: SMTP settings anchor missing")
    config_file.write_text(config_text.replace(anchor, anchor + "    resend_api_key: str | None = None\n"))

mailer_file = root / "backend/app/services/mailer.py"
mailer_file.write_text("""import asyncio
import smtplib
from email.message import EmailMessage
import httpx
from app.core.config import settings


def email_delivery_configured() -> bool:
    return bool(settings.smtp_from_email and (settings.resend_api_key or settings.smtp_host))


async def _send_email(to_email: str, subject: str, body: str) -> None:
    if not email_delivery_configured():
        raise RuntimeError("email_delivery_not_configured")
    if settings.resend_api_key:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.resend_api_key}"},
                json={"from": settings.smtp_from_email, "to": [to_email], "subject": subject, "text": body},
            )
            response.raise_for_status()
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from_email
    msg["To"] = to_email
    msg.set_content(body)

    def _send():
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password or "")
            server.send_message(msg)

    await asyncio.to_thread(_send)


async def send_verification_email(to_email: str, token: str) -> None:
    await _send_email(
        to_email,
        "Verify your NEO account",
        f"Your NEO email verification code is:\\n\\n{token}\\n\\nEnter this code in the NEO app. It expires in 24 hours.",
    )


async def send_family_invitation_email(to_email: str, token: str) -> None:
    link = f"{settings.public_app_url.rstrip('/')}/accept-family-invitation?token={token}"
    await _send_email(
        to_email,
        "You have a NEO family invitation",
        f"You were invited to join a NEO family space.\\n\\nInvitation code: {token}\\n\\nA web link may also be configured here: {link}\\nThe invitation expires in 7 days.",
    )


async def send_password_reset_email(to_email: str, token: str) -> None:
    await _send_email(
        to_email,
        "Reset your NEO password",
        f"A password reset was requested for your NEO account.\\n\\nOne-time reset code: {token}\\n\\nThe code expires in 30 minutes. If you did not request this, ignore this email.",
    )
""")
print("Added Resend HTTPS email transport support to RC5 source repair.");
