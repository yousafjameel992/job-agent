import feedparser, json, os, smtplib
from email.message import EmailMessage
from urllib.parse import quote

QUERIES = [
    "DVM jobs Pakistan fresh",
    "veterinary officer jobs Pakistan",
    "MPhil pathology jobs Pakistan",
    "lecturer veterinary pathology Pakistan",
    "research officer livestock Pakistan jobs",
    "veterinary jobs PPSC FPSC",
    "animal health jobs Pakistan DVM",
    "poultry veterinarian jobs Pakistan",
    "diagnostic laboratory jobs pathology Pakistan",
    "18 years education jobs Pakistan fresh",
    "16 years education jobs Pakistan fresh",
]

GOOD = {
    "pathology": 5, "dvm": 5, "veterinary": 4, "veterinarian": 4,
    "mphil": 4, "m.phil": 4, "18 years": 4, "16 years": 3,
    "fresh": 3, "lecturer": 3, "research officer": 3,
    "livestock": 3, "animal health": 3, "poultry": 2,
    "diagnostic": 2, "laboratory": 2, "dera ghazi khan": 3, "dg khan": 3,
}

BAD = ["mbbs", "fcps", "nurse", "10 years experience",
       "15 years experience", "retired"]

seen_file = "seen.json"
seen = set(json.load(open(seen_file))) if os.path.exists(seen_file) else set()
jobs = []

for q in QUERIES:
    url = f"https://news.google.com/rss/search?q={quote(q)}&hl=en-PK&gl=PK&ceid=PK:en"
    for item in feedparser.parse(url).entries:
        text = (item.title + " " + getattr(item, "summary", "")).lower()
        if item.link in seen:
            continue
        if any(b in text for b in BAD):
            continue
        score = sum(v for k, v in GOOD.items() if k in text)
        if score >= 4:
            jobs.append((score, item.title, item.link))
            seen.add(item.link)

jobs.sort(reverse=True)
json.dump(list(seen), open(seen_file, "w"))

if jobs:
    body = "New jobs for DVM + MPhil Pathology (Fresh)\n\n"
    for score, title, link in jobs[:20]:
        body += f"[{score} match] {title}\n{link}\n\n"

    msg = EmailMessage()
    msg["Subject"] = f"{len(jobs)} New DVM / Pathology Jobs - Pakistan"
    msg["From"] = os.environ["EMAIL_FROM"]
    msg["To"] = os.environ["EMAIL_TO"]
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(os.environ["EMAIL_FROM"], os.environ["EMAIL_PASSWORD"])
        s.send_message(msg)

    print(f"Email sent: {len(jobs)} jobs")
else:
    print("No new job today")
