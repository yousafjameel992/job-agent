import feedparser, json, os, smtplib, requests, re, urllib3
from email.message import EmailMessage
from urllib.parse import quote, urljoin
from bs4 import BeautifulSoup

urllib3.disable_warnings()

QUERIES = [
    # Govt
    "DVM jobs Pakistan fresh -India",
    "veterinary officer jobs Pakistan -India",
    "MPhil pathology jobs Pakistan -India",
    "lecturer veterinary pathology Pakistan",
    "research officer livestock Pakistan jobs",
    "animal health jobs Pakistan DVM",
    "diagnostic laboratory jobs pathology Pakistan",
    "18 years education jobs Pakistan fresh",
    "16 years education jobs Pakistan fresh",
    "site:ppsc.gop.pk veterinary OR livestock OR pathology",
    "site:fpsc.gov.pk veterinary OR livestock OR pathology",
    # WHO / FAO / UN
    "site:unjobs.org Pakistan FAO OR WHO veterinary OR animal health",
    "site:jobs.fao.org Pakistan veterinary OR laboratory OR One Health",
    "site:who.int Pakistan jobs One Health OR AMR",
    "FAO jobs Pakistan animal health",
    "WHO jobs Pakistan One Health AMR",
    "UN jobs Pakistan livestock veterinary",
    "One Health jobs Pakistan",
    "zoonotic diseases jobs Pakistan",
    # Private sector
    "poultry veterinarian jobs Pakistan private",
    "veterinary doctor jobs Pakistan poultry company",
    "DVM jobs poultry farm Pakistan",
    "animal health sales jobs Pakistan DVM",
    "veterinary pharma jobs Pakistan",
    "technical services veterinarian Pakistan jobs",
    "dairy farm veterinarian jobs Pakistan",
    "feed mill jobs Pakistan DVM nutritionist",
    "K&N jobs Pakistan veterinary",
    "Big Bird poultry jobs Pakistan",
    "Sabirs poultry jobs Pakistan",
    "CP Pakistan jobs veterinary",
    "Nestle Pakistan jobs dairy livestock",
    "Engro jobs Pakistan livestock dairy",
    "Hilton Pharma animal health jobs Pakistan",
    "private diagnostic laboratory jobs Pakistan pathology",
    "private university lecturer veterinary Pakistan jobs",
    "NGO livestock jobs Pakistan veterinary",
    "site:rozee.pk veterinary OR DVM OR poultry",
    "site:mustakbil.com veterinary OR DVM OR livestock",
    "site:linkedin.com/jobs Pakistan veterinarian OR DVM",
]

SITES = [
    ("PPSC", "https://www.ppsc.gop.pk/"),
    ("FPSC", "https://www.fpsc.gov.pk/"),
    ("UN Pakistan", "https://jobs.un.org.pk/"),
    ("UNjobs Pakistan", "https://unjobs.org/duty_stations/pakistan"),
    ("Rozee", "https://www.rozee.pk/job/jsearch/q/veterinary"),
    ("Mustakbil", "https://www.mustakbil.com/jobs/search?query=veterinary"),
]

GOOD = {
    "pathology": 5, "dvm": 5, "veterinary": 4, "veterinarian": 4,
    "mphil": 4, "m.phil": 4, "18 years": 4, "16 years": 3,
    "fresh": 3, "lecturer": 3, "research officer": 3,
    "livestock": 3, "animal health": 3, "poultry": 3,
    "diagnostic": 2, "laboratory": 2, "dera ghazi khan": 3, "dg khan": 3,
    "pakistan": 3, "punjab": 2, "lahore": 2, "karachi": 2,
    "islamabad": 2, "faisalabad": 2, "multan": 2, "peshawar": 2,
    "fao": 4, "who": 3, "undp": 3, "unicef": 3,
    "one health": 5, "zoonotic": 5, "amr": 4, "antimicrobial": 4,
    "epidemiology": 4, "surveillance": 3,
    "ppsc": 3, "fpsc": 3, "advertisement": 2,
    "poultry farm": 3, "dairy": 3, "feed mill": 3, "hatchery": 3,
    "breeder": 2, "broiler": 2, "layer": 2, "pharma": 2,
    "technical services": 3, "nutritionist": 2, "ngo": 2,
    "k&n": 3, "big bird": 3, "sabirs": 3, "nestle": 3, "engro": 3,
}

BAD = ["mbbs", "fcps", "nurse", "10 years experience",
       "15 years experience", "retired", "india", "indian",
       "delhi", "mumbai", "bangalore", "chennai", "kolkata",
       "naukri", "bangladesh", "nepal", "sri lanka", "afghanistan",
       "kenya", "ethiopia", "nigeria", "geneva", "bangkok",
       "sales representative fmcg", "insurance", "real estate"]

PAKISTAN_WORDS = ["pakistan", "punjab", "ppsc", "fpsc", "lahore",
                  "karachi", "islamabad", "faisalabad", "multan",
                  "peshawar", "quetta", "sindh", "khyber", "balochistan",
                  "dera ghazi khan", "dg khan", "rawalpindi",
                  "gujranwala", "sialkot", "sahiwal", "bahawalpur"]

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

for q in QUERIES:
    url = f"https://news.google.com/rss/search?q={quote(q)}&hl=en-PK&gl=PK&ceid=PK:en"
    for item in feedparser.parse(url).entries:
        add_job(item.title + " " + getattr(item, "summary", "")[:200], item.link, "Google")

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
for source, site in SITES:
    try:
        r = requests.get(site, headers=headers, timeout=40, verify=False)
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            title = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
            link = urljoin(site, a["href"])
            add_job(title + " Pakistan", link, source)
        print(source, "checked")
    except Exception as e:
        print(source, "failed:", e)

jobs.sort(reverse=True)
jobs = jobs[:30]
json.dump(list(seen), open(seen_file, "w"))

def ai_summary(jobs):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        print("AI: no key found")
        return ""
    listing = "\n".join(f"{i+1}. {t}\n{link}" for i, (s, t, link) in enumerate(jobs[:15]))
    prompt = f"""Candidate: DVM + MPhil Pathology, fresh, Pakistan, DG Khan.
Jobs can be government, WHO/FAO/UN, or private sector (poultry, dairy, pharma, labs, NGOs).
For each job below write in simple English:
- Job title, organization, and sector (Govt / UN / Private)
- City
- Qualification needed (write 'not mentioned' if unknown, do not guess)
- Experience needed (write 'not mentioned' if unknown, do not guess)
- Last date (write 'not mentioned' if unknown, do not guess)
- Can he apply? YES / NO / MAYBE, with one line reason
Put YES jobs first. Keep it short. Keep the link with each job.

Jobs:
{listing}"""
    for model in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            r = requests.post(url, headers={"x-goog-api-key": key},
                              json={"contents": [{"parts": [{"text": prompt}]}]},
                              timeout=60)
            data = r.json()
            if "candidates" in data:
                print("AI worked with model:", model)
                return data["candidates"][0]["content"]["parts"][0]["text"]
            print("AI error", model, r.status_code, r.text[:300])
        except Exception as e:
            print("AI failed", model, e)
    return ""

if jobs:
    summary = ai_summary(jobs)
    if summary:
        body = "AI checked these jobs for DVM + MPhil Pathology (Pakistan: Govt + UN + Private)\n\n" + summary
        body += "\n\n--- All links ---\n\n"
    else:
        body = "New jobs - Pakistan only (Govt + WHO/FAO/UN + PPSC/FPSC + Private)\n\n"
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
