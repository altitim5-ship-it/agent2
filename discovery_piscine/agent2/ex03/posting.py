import os, re, sys, json, base64, urllib.request

GROQ_URL   = "https://api.groq." + "com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_FILE  = os.path.join(SCRIPT_DIR, "index.html")
JOBS_FILE  = os.path.join(SCRIPT_DIR, "jobs.txt")

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Job Postings</title><link rel="stylesheet" href="style.css"></head>
<body>
<header class="site-header"><div class="header-inner"><p class="publication-label">Communications</p><h1 class="publication-name">We're Hiring</h1><p class="publication-tagline">Come build something worth building.</p></div></header>
<main class="container"><div class="postings-list"><!-- JOB_POSTINGS --></div></main>
<footer class="site-footer"><p>Agentic 2x0 &mdash; Two Minds, One Voice &mdash; Discovery Piscine AI</p></footer>
</body></html>"""

def load_env():
    for d in [SCRIPT_DIR, os.path.dirname(SCRIPT_DIR)]:
        p = os.path.join(d, ".env")
        if os.path.exists(p):
            for l in open(p, encoding="utf-8"):
                if "=" in l and not l.strip().startswith("#"):
                    k, v = l.strip().split("=", 1)
                    os.environ[k.strip()] = v.strip()
            return

def call_ai(sys_p, usr_p):
    key = os.environ.get("GROQ_API_KEY", "").strip()
    payload = json.dumps({"model": GROQ_MODEL, "messages": [{"role": "system", "content": sys_p}, {"role": "user", "content": usr_p}], "temperature": 0.5, "max_tokens": 600}).encode("utf-8")
    req = urllib.request.Request(GROQ_URL, data=payload, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "python-urllib/3"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"].strip()

def load_jobs():
    chunks = re.split(r'^---$', open(JOBS_FILE, encoding="utf-8").read(), flags=re.MULTILINE)
    return ['\n'.join(l for l in c.split('\n') if not l.strip().startswith('#')).strip() for c in chunks if c.strip()]

SYSTEM_PROMPT = """You are a communications specialist writing job postings for a modern tech company.
Every posting must strictly follow this 4-part structure:
1. A compelling title that makes the role sound worth applying for.
2. A company pitch of 2 sentences maximum.
3. A structured, scannable requirements section using clean bullet points.
4. A closing sentence that gives the reader a clear reason to act now.
HIERARCHY RULE: Structure and scannability strictly take priority over creative style. Do not use markdown formatting like ** or ##."""

STYLE_REF = """We don't just maintain systems; we build the backbone that keeps thousands of users moving without a hitch. Last year, when traffic spiked tenfold overnight, our engineers didn't panic—they rewrote the rules on the fly. If you are the kind of person who looks at a messy data pipeline and sees a puzzle waiting to be solved, pull up a chair."""

if __name__ == "__main__":
    load_env()
    jobs = load_jobs()
    en_sys = SYSTEM_PROMPT + "\nWrite in sharp English.\nStyle reference:\n" + STYLE_REF
    ar_sys = SYSTEM_PROMPT + "\nWrite and culturally adapt into natural, engaging Arabic (not literal translation).\nStyle reference:\n" + STYLE_REF
    cards = ['<h2 style="font-family: Georgia, serif;">English Postings</h2>']
    for i, j in enumerate(jobs, 1):
        print(f"Processing {i}/3 EN...")
        txt = call_ai(en_sys, f"Turn this brief into a posting:\n{j}")
        ps = "\n".join(f"<p>{l.strip()}</p>" if l.strip() else "<br>" for l in txt.split("\n"))
        cards.append(f'<div class="posting"><div class="posting-number">Position {i} &mdash; EN</div>{ps}</div>')
    cards.append('<h2 style="font-family: Georgia, serif; margin-top: 2rem;" dir="rtl">النسخة العربية</h2>')
    for i, j in enumerate(jobs, 1):
        print(f"Processing {i}/3 AR...")
        txt = call_ai(ar_sys, f"Turn this brief into a posting:\n{j}")
        ps = "\n".join(f"<p>{l.strip()}</p>" if l.strip() else "<br>" for l in txt.split("\n"))
        cards.append(f'<div class="posting" dir="rtl" style="border-left:1px solid #e0e0e0; border-right:5px solid #1a6b3c;"><div class="posting-number">الوظيفة {i} &mdash; AR</div>{ps}</div>')
    open(HTML_FILE, "w", encoding="utf-8").write(HTML_TEMPLATE.replace("<!-- JOB_POSTINGS -->", "\n".join(cards)))
    print("DONE 6 POSTINGS!")