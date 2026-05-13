"""gmail_watcher_sentinel.py — Gmail polling sentinel (Phase 2).

Polls Gmail for Important+Unread emails every GMAIL_POLL_INTERVAL seconds.
Creates email-*.md action files in /Needs_Action. Deduplicates via
/Logs/gmail-processed.log. Never crashes on transient API errors.

Run: uv run python gmail_watcher.py  |  Stop: Ctrl-C
"""
import os
import re
import signal
import time
from base64 import urlsafe_b64decode
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from orchestrator.vault import Vault

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
_stop = False


def _build_gmail_service(credentials_path: str, token_path: str):
    creds = None
    token = Path(token_path)
    if token.exists():
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        token.write_text(creds.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=creds)


def _load_processed_ids(log_path: Path) -> set:
    if not log_path.exists():
        return set()
    return {line.strip() for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()}


def _slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:40]


def _extract_body(payload: dict) -> tuple[str, bool]:
    has_attachment = False
    snippet = ""

    def walk(part):
        nonlocal has_attachment, snippet
        mime = part.get("mimeType", "")
        if mime == "text/plain" and not snippet:
            data = part.get("body", {}).get("data", "")
            if data:
                snippet = urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")[:500]
        elif mime.startswith("multipart/"):
            for sub in part.get("parts", []):
                walk(sub)
        elif part.get("filename"):
            has_attachment = True

    walk(payload)
    return snippet or "(no text body)", has_attachment


def _get_header(headers: list, name: str) -> str:
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def poll_gmail(service, processed_ids: set, vault: Vault) -> list:
    new_ids = []
    try:
        result = service.users().messages().list(
            userId="me", q="label:important is:unread"
        ).execute()
    except HttpError as exc:
        vault.log("gmail_watcher_sentinel", "poll", "none", f"list error: {exc}", "ERROR")
        return []

    messages = result.get("messages", [])
    for msg_ref in messages:
        msg_id = msg_ref["id"]
        if msg_id in processed_ids:
            continue
        try:
            msg = service.users().messages().get(userId="me", id=msg_id, format="full").execute()
        except HttpError as exc:
            vault.log("gmail_watcher_sentinel", "poll", msg_id, f"get error: {exc}", "ERROR")
            continue
        headers = msg.get("payload", {}).get("headers", [])
        sender = _get_header(headers, "From")
        subject = _get_header(headers, "Subject") or "(no subject)"
        date_str = _get_header(headers, "Date")
        try:
            from email.utils import parsedate_to_datetime
            received_at = parsedate_to_datetime(date_str).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            received_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        body_snippet, has_attachment = _extract_body(msg.get("payload", {}))
        sender_slug = _slugify(sender.split("@")[0].split("<")[-1])
        subject_slug = _slugify(" ".join(subject.split()[:5]))
        filename = f"email-{sender_slug}-{subject_slug}.md"
        dest = vault.path / "Needs_Action" / filename
        if dest.exists():
            ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
            filename = f"email-{sender_slug}-{subject_slug}_{ts}.md"
            dest = vault.path / "Needs_Action" / filename
        content = (
            f"---\nsource: gmail\nsender: {sender}\nsubject: {subject}\n"
            f"received_at: {received_at}\nbody_snippet: |\n  {body_snippet.replace(chr(10), chr(10)+'  ')}\n"
            f"gmail_message_id: {msg_id}\nstatus: Pending\nhas_attachment: {'true' if has_attachment else 'false'}\n---\n\n"
            f"# Email: {subject}\n\nFrom: {sender}\nReceived: {received_at}\n\n> {body_snippet[:200]}\n\n"
            f"---\n*Auto-generated by gmail_watcher_sentinel on arrival.*\n"
        )
        dest.write_text(content, encoding="utf-8")
        proc_log = vault.path / "Logs" / "gmail-processed.log"
        os.makedirs(proc_log.parent, exist_ok=True)
        with open(proc_log, "a", encoding="utf-8") as fh:
            fh.write(msg_id + "\n")
        processed_ids.add(msg_id)
        new_ids.append(msg_id)
        vault.log("gmail_watcher_sentinel", "found", filename, f"new email from {sender}")
    return new_ids


def main() -> None:
    load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")
    vault_path = os.environ.get("VAULT_PATH", "").strip()
    creds_path = os.environ.get("GOOGLE_CREDENTIALS_PATH", "").strip()
    token_path = os.environ.get("GOOGLE_TOKEN_PATH", "").strip()
    interval = int(os.environ.get("GMAIL_POLL_INTERVAL", "60"))
    for var, val in [("VAULT_PATH", vault_path), ("GOOGLE_CREDENTIALS_PATH", creds_path), ("GOOGLE_TOKEN_PATH", token_path)]:
        if not val:
            raise EnvironmentError(f"{var} is not set.")
    vault = Vault(vault_path)
    vault.log("gmail_watcher_sentinel", "init", "none", f"authenticating Gmail service")
    try:
        service = _build_gmail_service(creds_path, token_path)
    except RefreshError as exc:
        vault.log("gmail_watcher_sentinel", "init", "none", f"auth failed: {exc}", "CRITICAL")
        raise
    vault.log("gmail_watcher_sentinel", "init", "none", "Gmail service authenticated")
    print(f"[INFO] gmail_watcher | STEP: init | FILE: none | MSG: Gmail service authenticated")
    print(f"[INFO] gmail_watcher | STEP: watch | FILE: none | MSG: polling Gmail (interval={interval}s) — Ctrl+C to stop")
    proc_log = vault.path / "Logs" / "gmail-processed.log"
    processed_ids = _load_processed_ids(proc_log)

    def _shutdown(signum, frame):
        global _stop
        _stop = True

    signal.signal(signal.SIGTERM, _shutdown)
    try:
        while not _stop:
            new_ids = poll_gmail(service, processed_ids, vault)
            if new_ids:
                print(f"[INFO] gmail_watcher | STEP: poll | FILE: none | MSG: {len(new_ids)} new email(s) processed")
            time.sleep(interval)
    except KeyboardInterrupt:
        print("[INFO] gmail_watcher stopped cleanly.")


if __name__ == "__main__":
    main()
