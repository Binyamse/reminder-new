
import os
import smtplib
import ssl
from email.message import EmailMessage
from datetime import datetime, date, timedelta
import calendar
from zoneinfo import ZoneInfo
from apscheduler.schedulers.blocking import BlockingScheduler

TZ = os.getenv("TZ", "Africa/Addis_Ababa")
SCHEDULE_HOUR = int(os.getenv("SCHEDULE_HOUR", "9"))
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER or "no-reply@example.com")
SMTP_TO = [addr.strip() for addr in os.getenv("SMTP_TO", "").split(",") if addr.strip()]
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() in ("1","true","yes","y")
SMTP_USE_SSL = os.getenv("SMTP_USE_SSL", "false").lower() in ("1","true","yes","y")

SMTP_TLS_INSECURE = os.getenv("SMTP_TLS_INSECURE", "false").lower() in ("1","true","yes","y")
SMTP_TLS_MIN_VERSION = os.getenv("SMTP_TLS_MIN_VERSION", "").upper()

tz = ZoneInfo(TZ)

def is_last_day_of_month(d: date) -> bool:
    last_day = calendar.monthrange(d.year, d.month)[1]
    return d.day == last_day

def first_day_next_month(d: date) -> date:
    year = d.year + (1 if d.month == 12 else 0)
    month = 1 if d.month == 12 else d.month + 1
    return date(year, month, 1)

def due_date_for_month_end(d: date) -> date:
    fdnm = first_day_next_month(d)
    return fdnm + timedelta(days=4)

def build_tls_context():
    context = ssl.create_default_context()
    if SMTP_TLS_MIN_VERSION == "TLSV1_2":
        context.minimum_version = ssl.TLSVersion.TLSv1_2
    elif SMTP_TLS_MIN_VERSION == "TLSV1_3":
        context.minimum_version = ssl.TLSVersion.TLSv1_3
    if SMTP_TLS_INSECURE:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        print("[WARN] TLS verification disabled!")
    return context

def send_email(subject, body):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = SMTP_FROM
    msg["To"] = ", ".join(SMTP_TO)
    msg.set_content(body)

    print(f"[INFO] Sending email to {SMTP_TO}: {subject}")
    if SMTP_USE_SSL:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=build_tls_context()) as server:
            if SMTP_USER and SMTP_PASS:
                server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            if SMTP_USE_TLS:
                server.starttls(context=build_tls_context())
                server.ehlo()
            if SMTP_USER and SMTP_PASS:
                server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
    print("[INFO] Email sent.")

def build_messages(today: date):
    messages = []
    if is_last_day_of_month(today):
        days_left = 5
        due = due_date_for_month_end(today)
        messages.append(("Report Reminder",
                         f"Dear Director, {days_left} days remain before report date.\n\nDue date: {due.strftime('%A, %B %d, %Y')}\n"))
    if 1 <= today.day <= 5:
        prev_month_last_day = today.replace(day=1) - timedelta(days=1)
        days_left = 6 - today.day
        due = due_date_for_month_end(prev_month_last_day)
        messages.append(("Report Reminder",
                         f"Dear Director, {days_left} days remain before report date.\n\nDue date: {due.strftime('%A, %B %d, %Y')}\n"))
    return messages

def daily_job():
    now = datetime.now(tz)
    print(f"[INFO] Running daily job at {now.isoformat()}")
    for subject, body in build_messages(now.date()):
        send_email(subject, body)

if __name__ == "__main__":
    if os.getenv("TEST_SEND","").lower() in ("1","true","yes","y"):
        daily_job()
        raise SystemExit(0)
    scheduler = BlockingScheduler(timezone=tz)
    scheduler.add_job(daily_job, "cron", hour=SCHEDULE_HOUR, minute=0)
    print(f"[INFO] Scheduler started. Timezone={TZ}, Hour={SCHEDULE_HOUR:02d}:00")
    try:
        scheduler.start()
    except (KeyboardInterrupt,SystemExit):
        print("[INFO] Shutting down scheduler.")
