"""Check triage records before they reach the tracker.

Reads {"reports": [...], "results": [...]} from standard input and prints OK or one error per line.
Uses the standard library only. Reads no files, writes no files and opens no network connection.
"""
import json
import sys

FIELDS = ["id", "status", "category", "severity", "component", "evidence_quote", "confidence"]
CATEGORIES = ["functional", "ui", "performance", "security", "data"]
SEVERITIES = ["S1", "S2", "S3"]
SURFACES = ["web", "ios", "android", "api", "unknown"]
AREAS = ["cart", "checkout", "customers", "dashboard", "export", "invoices", "login", "notifications",
         "orders", "profile", "reports", "search", "settings", "wishlist"]


def record_errors(row: dict, text: str) -> list[str]:
    if sorted(row) != sorted(FIELDS):
        return [f"fields must be exactly {', '.join(FIELDS)}"]
    errors = []
    confidence = row["confidence"]
    if not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
        errors.append("confidence must be a number from 0 to 1")
    filled = [row[k] for k in ("category", "severity", "component", "evidence_quote")]
    if row["status"] == "cannot_extract":
        if any(v is not None for v in filled):
            errors.append("cannot_extract needs null category, severity, component and evidence_quote")
        return errors
    if row["status"] != "ok":
        return errors + ["status must be ok or cannot_extract"]
    if row["category"] not in CATEGORIES:
        errors.append(f"category must be one of {', '.join(CATEGORIES)}")
    if row["severity"] not in SEVERITIES:
        errors.append("severity must be S1, S2 or S3")
    surface, _, area = str(row["component"]).partition("/")
    if surface not in SURFACES or area not in AREAS:
        errors.append(f"component must be surface/area with surface in {', '.join(SURFACES)} and area in {', '.join(AREAS)}")
    quote = row["evidence_quote"]
    if not isinstance(quote, str) or not quote.strip() or quote not in text:
        errors.append("evidence_quote must be copied word for word from the report")
    elif len(quote.split()) > 20:
        errors.append("evidence_quote is longer than 20 words")
    if row["category"] == "security" and row["severity"] == "S3":
        errors.append("a security bug cannot be S3")
    return errors


def check(payload: dict) -> list[str]:
    reports = {r["id"]: r["text"] for r in payload["reports"]}
    rows = payload["results"]
    if [r.get("id") for r in rows] != list(reports):
        return ["ids must match the reports, one record each, in input order"]
    return [f"{row['id']}: {e}" for row in rows for e in record_errors(row, reports[row["id"]])]


def main() -> int:
    try:
        errors = check(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        print(f'bad input, expected {{"reports": [...], "results": [...]}}: {e!r}')
        return 2
    print("\n".join(errors) if errors else "OK")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
