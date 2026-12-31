import feedparser, json, os, smtplib, requests, re
from email.message import EmailMessage
from urllib.parse import quote, urljoin
from bs4 import BeautifulSoup

QUERIES = [
    "DVM jobs Pakistan fresh -India",
    "veterinary officer jobs Pakistan -India",
    "MPhil pathology jobs Pakistan -India",
    "lecturer veterinary pathology Pakistan",
    "research officer livestock Pakistan jobs",
    "animal health jobs Pakistan DVM",
    "poultry veterinarian jobs Pakistan",
    "diagnostic laboratory jobs pathology Pakistan",
    "18 years education jobs Pakistan fresh",
    "16 years education jobs Pakistan fresh",
    "site:ppsc.gop.pk veterinary OR livestock OR pathology",
    "site:fpsc.gov.pk veterinary OR livestock OR pathology",
    "site:unjobs.org Pakistan FAO OR WHO veterinary OR animal health",
    "site:jobs.fao.org Pakistan veterinary OR laboratory OR One Health",
    "site:who.int Pakistan jobs One Health OR AMR",
    "FAO jobs Pakistan animal health",
    "WHO jobs Pakistan One Health AMR",
    "UN jobs Pakistan livestock veterinary",
    "One Health jobs Pakistan",
    "zoonotic diseases jobs Pakistan",
]

# Direct websites: PPSC, FPSC, UN Pakistan, UNjobs Pakistan
SITES = [
    ("PPSC", "https://www.ppsc.gop.pk/"),
    ("FPSC", "https://www.fpsc.gov.pk/"),
    ("UN Pakistan", "https://jobs.un.org.pk/"),
    ("UNjobs Pakistan", "https://unjobs.org/duty_stations/pakistan"),
]

GOOD = {
    "pathology": 5, "dvm": 5, "veterinary": 4, "veterinarian": 4,
    "mphil": 4, "m.phil": 4, "18 years": 4, "16 years": 3,
    "fresh": 3, "lecturer": 3, "research officer": 3,
    "livestock": 3, "animal health": 3, "poultry": 2,
    "diagnostic": 2, "laboratory": 2, "dera ghazi khan": 3, "dg khan": 3,
    "pakistan": 3, "punjab": 2, "lahore": 2, "karachi": 2,
    "islamabad": 2, "faisalabad": 2, "multan": 2, "peshawar": 2,
    "fao": 4, "who": 3, "undp": 3, "unicef": 3,
    "one health": 5, "zoonotic": 5, "amr": 4, "antimicrobial": 4,
    "epidemiology": 4, "surveillance": 3,
    "ppsc": 3, "fpsc": 3, "advertisement": 2,
}

BAD = ["mbbs", "fcps", "nurse", "10 years experience",
       "15 years experience", "retired", "india", "indian",
       "delhi", "mumbai", "bangalore", "chennai", "kolkata",
       "naukri", "bangladesh", "nepal", "sri lanka", "afghanistan",
       "kenya", "ethiopia", "nigeria", "geneva", "bangkok"]

PAKISTAN_WORDS = ["pakistan", "punjab", "ppsc", "fpsc", "lahore",
                  "karachi", "islamabad", "faisalabad", "multan",
                  "peshawar", "quetta", "sindh", "khyber", "balochistan",
                  "dera ghazi khan", "dg khan", "rawalpindi"]

seen_file = "seen.json"
seen = set(json.load(open(seen_file))) if os.path.exists(seen_file) else set()
jobs = []

def add_job(title, link, source):
    text = (title + " " + source).lower()
    if not title or len(title) < 15 or link in seen:
        return
    if ".in/" in link or any(b in text for b in BAD):
        return
    if source == "Google" and not any(p in text for p in PAKISTAN_WORDS):
        return
    score = sum(v for k, v in GOOD.items() if k in text)
    if score >= 5:
        jobs.append((score, f"[{source}] {title}", link))
        seen.add(link)

# 1) Google News search
for q in QUERIES:
    url = f"https://news.google.com/rss/search?q={quote(q)}&hl=en-PK&gl=PK&ceid=PK:en"
    for item in feedparser.parse(url).entries:
        add_job(item.title + " " + getattr(item, "summary", "")[:200], item.link, "Google")

# 2) Direct websites
headers = {"User-Agent": "Mozilla/5.0"}
for source, site in SITES:
    try:
        r = requests.get(site, headers=headers, timeout=20)
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            title = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
            link = urljoin(site, a["href"])
            add_job(title + " Pakistan", link, source)
        print(source, "checked")
    except Exception as e:
        print(source, "failed:", e)

jobs.sort(reverse=True)
jobs = jobs[:25]
json.dump(list(seen), open(seen_file, "w"))

# 3) AI summary
def ai_summary(jobs):
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        return ""
    listing = "\n".join(f"{i+1}. {t}\n{link}" for i, (s, t, link) in enumerate(jobs[:15]))
    prompt = f"""Candidate: DVM + MPhil Pathology, fresh, Pakistan, DG Khan.
For each job below write in simple English:
- Job title and organization
- City
- Qualification needed (write 'not mentioned' if unknown, do not guess)
- Last date (write 'not mentioned' if unknown, do not guess)
- Can he apply? YES / NO / MAYBE, with one line reason
Put YES jobs first. Keep it short. Keep the link with each job.

Jobs:
{listing}"""
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=60)
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print("AI failed:", e)
        return ""

if jobs:
    summary = ai_summary(jobs)
    if summary:
        body = "AI checked these jobs for DVM + MPhil Pathology (Pakistan only)\n\n" + summary
        body += "\n\n--- All links ---\n\n"
    else:
        body = "New jobs - Pakistan only (Govt + WHO/FAO/UN + PPSC/FPSC)\n\n"
    for score, title, link in jobs:
        body += f"[{score} match] {title}\n{link}\n\n"

    msg = EmailMessage()
    msg["Subject"] = f"{len(jobs)} New DVM / Pathology Jobs - Pakistan"
    msg["From"] = os.environ["EMAIL_FROM"]
    msg["To"] = os.environ["EMAIL_TO"]
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(os.environ["EMAIL_FROM"], os.environ["EMAIL_PASSWORD"])
        s.send_message(msg)
    print(f"Email sent: {len(jobs)} jobs, AI summary: {bool(summary)}")
else:
    print("No new job today")
