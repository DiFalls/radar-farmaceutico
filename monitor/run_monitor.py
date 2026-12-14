"""Daily opportunity ingestion and reminder delivery for Radar Farmacêutico.

Google News RSS is a discovery source, not an authoritative verification source.
Unknown salary/schedule details are retained for manual review.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import smtplib
import sys
from email.message import EmailMessage
import time
from datetime import datetime, timezone
from urllib.parse import quote_plus, urlsplit, urlunsplit

import feedparser
import requests

BASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SECRET = os.environ["SUPABASE_SECRET_KEY"]
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT") or "465")
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip()
EMAIL_TO = os.getenv("EMAIL_TO", "").strip()
HEADERS = {
    "apikey": SECRET,
    "Authorization": f"Bearer {SECRET}",
    "Content-Type": "application/json",
}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)
NOW = datetime.now(timezone.utc)
QUERIES = json.load(open("config/search_queries.json", encoding="utf-8"))["queries"]

PHARMACY_TERMS = ("farmac", "farmácia", "farmaceut", "pharmacy", "residência")
CATEGORY_TERMS = {
    "public_exam": ("concurso", "edital", "concurso público"),
    "temporary_public_selection": ("seleção temporária", "processo seletivo", "temporário", "contrato temporário"),
    "residency": ("residência", "residente multiprofissional"),
    "research_scholarship": ("bolsa", "pesquisa", "pesquisador", "capes", "cnpq", "fiocruz", "iniciação científica"),
    "teaching": ("professor", "docência", "docente", "magistério"),
    "pharma_industry": ("assuntos regulatórios", "indústria farmacêutica", "garantia da qualidade", "controle de qualidade", "p&d", "desenvolvimento farmacêutico"),
    "clinical_pharmacy": ("hospital", "farmácia clínica", "assistência farmacêutica", "farmácia hospitalar"),
    "remote_work": ("remoto", "híbrido", "home office", "teletrabalho"),
}
DATE_RE = re.compile(r"(?:inscriç(?:ão|ões).{0,35}?(?:até|encerra(?:m)? em|prazo até)|(?:até|prazo final).{0,25}?inscriç(?:ão|ões))[^0-9]{0,12}(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", re.I)
MONEY_RE = re.compile(r"R\$\s*(\d{1,3}(?:\.\d{3})*(?:,\d{2})?|\d+(?:,\d{2})?)", re.I)
SALARY_CONTEXT_RE = re.compile(r"(?:salário|remuneração|vencimento|bolsa)\s*(?:bruto|mensal)?\s*(?:de|:|no valor de)?\s*(\d{1,3}(?:\.\d{3})*(?:,\d{2})?|\d+(?:,\d{2})?)", re.I)


def clean(value: str) -> str:
    value = html.unescape(re.sub(r"<[^>]+>", " ", value or ""))
    return re.sub(r"\s+", " ", value).strip()


def canonical_url(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), "", ""))


def classify(text: str) -> str:
    lowered = text.casefold()
    for category, terms in CATEGORY_TERMS.items():
        if any(term in lowered for term in terms):
            return category
    return "other"


def extract_salary(text: str):
    lowered = text.casefold()
    if not re.search(r"r\$|salário|remuneração|vencimento|bolsa de|por mês|mensais", lowered):
        return None, None
    matches = list(MONEY_RE.finditer(text))
    if not matches:
        matches = list(SALARY_CONTEXT_RE.finditer(text))
    values = []
    for match in matches:
        raw = match.group(1).replace(".", "").replace(",", ".")
        try:
            value = float(raw)
        except ValueError:
            continue
        if 300 <= value <= 100000:
            values.append(value)
    if not values:
        return None, None
    return min(values), max(values)

def extract_schedule(text: str):
    match = re.search(r"(12\s*[xX/]\s*36|\d{1,2}\s*(?:horas?)\s*(?:diárias|por dia|/dia)|\d{1,2}\s*h(?:oras?)?\s*/\s*semana)", text, re.I)
    return re.sub(r"\s+", "", match.group(1)).upper() if match else None


def extract_modality(text: str) -> str:
    t = text.casefold()
    if any(x in t for x in ("100% remoto", "totalmente remoto", "vaga remota", "trabalho remoto", "home office")):
        return "remote"
    if "híbrido" in t or "hibrido" in t:
        return "hybrid"
    if any(x in t for x in ("presencial", "no local", "onsite")):
        return "onsite"
    return "not_informed"


def extract_location(text: str):
    t = text.casefold()
    states = {
        "ce": ("ceará", "fortaleza", "sobral", "juazeiro do norte", "maracanaú", "caucaia"),
        "sp": ("são paulo", "sao paulo", "campinas", "santos"),
        "rj": ("rio de janeiro", "niterói"),
        "mg": ("belo horizonte", "minas gerais"),
        "ba": ("salvador", "bahia"),
        "pe": ("recife", "pernambuco"),
        "rn": ("natal", "rio grande do norte"),
        "pb": ("joão pessoa", "joao pessoa", "paraíba"),
        "pi": ("teresina", "piauí"),
        "ma": ("são luís", "sao luis", "maranhão"),
        "df": ("brasília", "brasilia", "distrito federal"),
    }
    for uf, places in states.items():
        if any(place in t for place in places):
            return uf.upper()
    match = re.search(r"\b([A-Z]{2})\b", text)
    return match.group(1) if match else None


def extract_deadline(text: str):
    match = DATE_RE.search(text)
    if not match:
        return None
    raw = match.group(1).replace("-", "/")
    try:
        day, month, year = [int(x) for x in raw.split("/")]
        if year < 100:
            year += 2000
        parsed = datetime(year, month, day, 23, 59, tzinfo=timezone.utc)
        if parsed.year < 2020 or parsed > NOW.replace(year=NOW.year + 5):
            return None
        return parsed.isoformat()
    except (ValueError, OverflowError):
        return None


def score_candidate(category: str, title: str, summary: str, modality: str, state: str | None, salary: float | None, deadline: str | None) -> tuple[int, dict]:
    text = (title + " " + summary).casefold()
    education_fit = 25 if any(x in text for x in PHARMACY_TERMS) else 12
    salary_fit = 20 if salary is not None else 10
    location_fit = 20 if modality == "remote" or (modality == "hybrid" and (state is None or state == "CE")) or state == "CE" else (12 if modality == "not_informed" or category in ("public_exam", "temporary_public_selection", "residency") else 4)
    urgency = 15 if deadline else (10 if any(x in text for x in ("inscrição", "inscrições", "edital", "vaga", "processo seletivo")) else 5)
    reliability = 4  # RSS discovery is preliminary until checked against the original source.
    career = 8 if category != "other" else 4
    parts = {"education_fit": education_fit, "salary": salary_fit, "location": location_fit, "urgency": urgency, "source_reliability": reliability, "career_potential": career}
    return min(100, sum(parts.values())), parts


def meets_known_filters(category: str, modality: str, state: str | None, salary: float | None, schedule: str | None) -> bool:
    # Keep unknown data for manual review; reject only proven mismatches.
    if category in ("public_exam", "temporary_public_selection", "residency", "research_scholarship", "teaching"):
        return True
    if modality == "onsite" and state and state != "CE":
        return False
    if schedule and re.sub(r"[^0-9]", "", schedule) == "1236":
        return salary is None or salary >= 2000
    if salary is not None:
        return salary > 2000
    return True


def supabase(method: str, path: str, **kwargs):
    response = SESSION.request(method, BASE_URL + "/rest/v1/" + path, timeout=30, **kwargs)
    if response.status_code >= 400:
        raise RuntimeError(f"Supabase {method} {path}: {response.status_code} {response.text[:500]}")
    return response


def telegram_send(text: str) -> bool:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False
    response = requests.post(
        f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
        json={"chat_id": TELEGRAM_CHAT_ID, "text": text[:4000], "disable_web_page_preview": True},
        timeout=20,
    )
    response.raise_for_status()
    return True


def email_send(subject: str, body: str) -> bool:
    if not all((SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD, EMAIL_TO)):
        return False
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = SMTP_USERNAME
    message["To"] = EMAIL_TO
    message.set_content(body)
    if SMTP_PORT == 465:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=25) as server:
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(message)
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=25) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(message)
    return True


def configured_channels() -> list[str]:
    channels = []
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        channels.append("telegram")
    if all((SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD, EMAIL_TO)):
        channels.append("email")
    return channels


def build_candidate(entry, query_name: str):
    title = clean(entry.get("title", ""))
    link = canonical_url(entry.get("link", ""))
    summary = clean(entry.get("summary", ""))
    combined = f"{title} {summary}"
    if not title or not link or not any(term in combined.casefold() for term in PHARMACY_TERMS):
        return None
    category = classify(combined)
    modality = extract_modality(combined)
    state = extract_location(combined)
    salary_min, salary_max = extract_salary(combined)
    schedule = extract_schedule(combined)
    if not meets_known_filters(category, modality, state, salary_min, schedule):
        return None
    deadline = extract_deadline(combined)
    fingerprint = hashlib.sha256(link.encode("utf-8")).hexdigest()
    score, breakdown = score_candidate(category, title, summary, modality, state, salary_min, deadline)
    record = {
        "title": title[:500],
        "description": summary[:4000],
        "category": category,
        "work_modality": modality,
        "work_state": state,
        "salary_min": salary_min,
        "salary_max": salary_max,
        "salary_period": "monthly" if salary_min is not None else None,
        "salary_informed": salary_min is not None,
        "schedule": schedule,
        "schedule_informed": schedule is not None,
        "registration_deadline": deadline,
        "source_url": link,
        "status": "under_review",
        "reliability": "preliminary",
        "ce_exam_access": "unknown" if category in ("public_exam", "temporary_public_selection") else "not_applicable",
        "opportunity_score": score,
        "score_breakdown": {**breakdown, "method": "weighted_heuristic_v2", "search_query": query_name},
        "eligibility_notes": "Descoberta via Google News RSS; confirmar requisitos, localidade, salário, jornada e prazo na publicação original.",
        "fingerprint": fingerprint,
        "last_checked_at": NOW.isoformat(),
        "last_updated_at": NOW.isoformat(),
    }
    return record


SOURCE_CACHE = {}

def get_source_id(query_name: str):
    if query_name in SOURCE_CACHE:
        return SOURCE_CACHE[query_name]
    name = f"Google News RSS — {query_name}"[:200]
    existing = supabase("GET", "sources", params={
        "select": "id", "name": f"eq.{name}", "limit": "1"
    }).json()
    if existing:
        source_id = existing[0]["id"]
    else:
        created = supabase("POST", "sources", headers={
            "Prefer": "return=representation"
        }, json={
            "name": name,
            "base_url": "https://news.google.com/",
            "source_type": "news",
            "active": True,
            "monitoring_notes": "Fonte de descoberta RSS; confirmar cada oportunidade na publicação original."
        }).json()
        source_id = created[0]["id"]
    SOURCE_CACHE[query_name] = source_id
    return source_id


def sync_opportunity(record: dict):
    fingerprint = record["fingerprint"]
    existing_response = supabase("GET", "opportunities", params={
        "select": "*", "fingerprint": f"eq.{fingerprint}", "limit": "1"
    })
    existing_rows = existing_response.json()
    old = existing_rows[0] if existing_rows else None
    saved_response = supabase(
        "POST",
        "opportunities?on_conflict=fingerprint",
        headers={"Prefer": "resolution=merge-duplicates,return=representation"},
        json=record,
    )
    saved_rows = saved_response.json()
    if not saved_rows:
        return "unchanged", None
    saved = saved_rows[0]
    if not old:
        return "new", saved
    tracked = ("description", "salary_min", "salary_max", "schedule", "work_modality", "registration_deadline", "status", "source_url")
    changes = {key: {"old": old.get(key), "new": saved.get(key)} for key in tracked if old.get(key) != saved.get(key)}
    if changes:
        supabase("POST", "opportunity_updates", json={
            "opportunity_id": saved["id"],
            "update_type": "new_information",
            "summary": "Informações da oportunidade atualizadas automaticamente; conferir a fonte original.",
            "previous_value": {k: v["old"] for k, v in changes.items()},
            "new_value": {k: v["new"] for k, v in changes.items()},
            "source_url": saved.get("source_url"),
        })
        return "updated", saved
    return "existing", saved


def collect_opportunities():
    counts = {"new": 0, "updated": 0, "existing": 0, "filtered": 0, "errors": 0}
    notifications = []
    seen = set()
    for query in QUERIES:
        rss_url = "https://news.google.com/rss/search?q=" + quote_plus(query["query"]) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419"
        try:
            response = requests.get(rss_url, timeout=25, headers={"User-Agent": "RadarFarmaceutico/1.0"})
            response.raise_for_status()
            feed = feedparser.parse(response.content)
            for entry in feed.entries[:25]:
                try:
                    record = build_candidate(entry, query["name"])
                    if not record:
                        counts["filtered"] += 1
                        continue
                    if record["fingerprint"] in seen:
                        continue
                    seen.add(record["fingerprint"])
                    record["source_id"] = get_source_id(query["name"])
                    state, saved = sync_opportunity(record)
                    counts[state] = counts.get(state, 0) + 1
                    if state in ("new", "updated") and saved:
                        label = "NOVA" if state == "new" else "ATUALIZADA"
                        notifications.append(f"{label}: {saved['title']}\n{saved.get('source_url','')}")
                except Exception as exc:
                    counts["errors"] += 1
                    print(f"entry_error [{query['name']}]: {exc}", file=sys.stderr)
        except Exception as exc:
            counts["errors"] += 1
            print(f"feed_error [{query['name']}]: {exc}", file=sys.stderr)
        time.sleep(0.2)
    return counts, notifications


def deliver_due_reminders():
    if not configured_channels():
        print("Nenhum canal de notificação configurado; lembretes permanecem pendentes.")
        return 0
    response = supabase("GET", "reminders", params={
        "select": "id,lead_days,scheduled_for,deadlines(title,due_at,source_url)",
        "status": "eq.pending",
        "scheduled_for": f"lte.{NOW.isoformat()}",
        "order": "scheduled_for.asc",
        "limit": "100",
    })
    sent = 0
    for reminder in response.json():
        deadline = reminder.get("deadlines") or {}
        message = (
            f"⏰ Radar Farmacêutico — lembrete de {reminder['lead_days']} dia(s)\n"
            f"{deadline.get('title', 'Compromisso')}\n"
            f"Prazo: {deadline.get('due_at', 'não informado')}\n"
            f"{deadline.get('source_url') or ''}"
        )
        try:
            delivered = []
            if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
                telegram_send(message)
                delivered.append("telegram")
            if all((SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD, EMAIL_TO)):
                email_send("Radar Farmacêutico — lembrete", message)
                delivered.append("email")
            if not delivered:
                continue
            supabase("PATCH", f"reminders?id=eq.{reminder['id']}", json={
                "status": "sent", "sent_at": NOW.isoformat()
            })
            sent += 1
        except Exception as exc:
            print(f"reminder_error [{reminder['id']}]: {exc}", file=sys.stderr)
            supabase("PATCH", f"reminders?id=eq.{reminder['id']}", json={"status": "failed"})
    return sent


def main():
    counts, notifications = collect_opportunities()
    sent = 0
    summary = (
        "💊 Radar Farmacêutico\n"
        f"Novas: {counts['new']} | Atualizadas: {counts['updated']} | "
        f"Já existentes: {counts['existing']} | Erros: {counts['errors']}\n\n"
        + ("\n\n".join(notifications[:40]) if notifications else "Nenhuma nova oportunidade nesta execução.")
    )
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        try:
            telegram_send(summary[:3900])
            sent = len(notifications)
        except Exception as exc:
            print(f"telegram_error: {exc}", file=sys.stderr)
    if all((SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD, EMAIL_TO)):
        try:
            email_send("Radar Farmacêutico — relatório diário", summary)
        except Exception as exc:
            print(f"email_error: {exc}", file=sys.stderr)
    if not configured_channels():
        print("Telegram e e-mail não configurados; notificações desativadas.")
    reminders = deliver_due_reminders()
    print(json.dumps({
        "checked_queries": len(QUERIES),
        "opportunities": counts,
        "telegram_notifications": sent,
        "reminders_sent": reminders,
        "configured_channels": configured_channels(),
        "timestamp": NOW.isoformat(),
    }, ensure_ascii=False))
    if counts["errors"] and counts["new"] == 0 and counts["updated"] == 0 and counts["existing"] == 0:
        raise SystemExit("Monitor terminou sem conseguir processar oportunidades; verifique os erros acima.")


if __name__ == "__main__":
    main()
