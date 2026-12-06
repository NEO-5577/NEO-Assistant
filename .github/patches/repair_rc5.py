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
    expect(theme.brightness, Brightness.dark);
    expect(theme.colorScheme.primary, NeoTheme.gold);
    expect(theme.colorScheme.secondary, NeoTheme.cyan);
  });
}
""")
print("Applied compatibility and smoke-test repairs.")
