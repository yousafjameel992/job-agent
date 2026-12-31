import feedparser, json, os, smtplib
from email.message import EmailMessage
from urllib.parse import quote

QUERIES = [
    "DVM jobs Pakistan fresh -India",
    "veterinary officer jobs Pakistan -India",
    "MPhil pathology jobs Pakistan -India",
    "lecturer veterinary pathology Pakistan",
    "research officer livestock Pakistan jobs",
    "veterinary jobs PPSC FPSC Punjab",
    "animal health jobs Pakistan DVM",
    "poultry veterinarian jobs Pakistan",
    "diagnostic laboratory jobs pathology Pakistan",
    "18 years education jobs Pakistan fresh",
    "16 years education jobs Pakistan fresh",
    "FAO jobs Pakistan animal health",
    "FAO Pakistan veterinary jobs",
    "WHO jobs Pakistan One Health",
    "WHO Pakistan AMR jobs",
    "UN jobs Pakistan livestock veterinary",
    "UNDP UNICEF jobs Pakistan health",
    "One Health jobs Pakistan",
    "zoonotic diseases jobs Pakistan",
    "epidemiology jobs Pakistan veterinary",
    "World Bank jobs Pakistan livestock",
]

GOOD = {
    "pathology": 5, "dvm": 5, "veterinary": 4, "veterinarian": 4,
    "mphil": 4, "m.phil": 4, "18 years": 4, "16 years": 3,
    "fresh": 3, "lecturer": 3, "research officer": 3,
    "livestock": 3, "animal health": 3, "poultry": 2,
    "diagnostic": 2, "laboratory": 2, "dera ghazi khan": 3, "dg khan": 3,
    "pakistan": 3, "punjab": 2, "lahore": 2, "karachi": 2,
    "islamabad": 2, "faisalabad": 2, "multan": 2, "peshawar": 2,
    "fao": 4, "who": 3, "undp": 3, "unicef": 3, "un jobs": 3,
    "one health": 5, "zoonotic": 5, "amr": 4, "antimicrobial": 4,
    "epidemiology": 4, "surveillance": 3,
}

BAD = ["mbbs", "fcps", "nurse", "10 years experience",
       "15 years experience", "retired",
       "india", "indian", "delhi", "mumbai", "bangalore", "bengaluru",
       "chennai", "kolkata", "pune", "ahmedabad", "uttar pradesh",
       "maharashtra", "karnataka", "tamil nadu", "gujarat",
       "rajasthan", "haryana", "kerala", "naukri",
       "bangladesh", "nepal", "sri lanka", "afghanistan", "kenya",
       "ethiopia", "nigeria", "geneva", "rome italy", "bangkok"]

PAKISTAN_WORDS = ["pakistan", "punjab", "ppsc", "fpsc", "lahore",
                  "karachi", "islamabad", "faisalabad", "multan",
                  "peshawar", "quetta", "sindh", "khyber", "balochistan",
                  "dera ghazi khan", "dg khan", "rawalpindi", "gujranwala"]

seen_file = "seen.json"
seen = set(json.load(open(seen_file))) if os.path.exists(seen_file) else set()
jobs = []

for q in QUERIES:
    url = f"https://news.google.com/rss/search?q={quote(q)}&hl=en-PK&gl=PK&ceid=PK:en"
    for item in feedparser.parse(url).entries:
        text = (item.title + " " + getattr(item, "summary", "")).lower()
        if item.link in seen:
            continue
        if ".in/" in item.link or item.link.endswith(".in"):
            continue
        if any(b in text for b in BAD):
            continue
        if not any(p in text for p in PAKISTAN_WORDS):
            continue
        score = sum(v for k, v in GOOD.items() if k in text)
        if score >= 5:
            jobs.append((score, item.title, item.link))
            seen.add(item.link)

jobs.sort(reverse=True)
json.dump(list(seen), open(seen_file, "w"))

if jobs:
    body = "New jobs for DVM + MPhil Pathology - Pakistan only (Govt + WHO/FAO/UN)\n\n"
    for score, title, link in jobs[:25]:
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
