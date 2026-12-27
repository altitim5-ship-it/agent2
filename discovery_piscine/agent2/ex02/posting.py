import os
import re
import sys
import json
import urllib.request
import urllib.error

GROQ_URL = "https://api.groq." + "com/openai/v1/chat/completions"
GROQ_MODEL     = "openai/gpt-oss-120b"
TEMPERATURE    = 0.5
MAX_TOKENS     = 600

SCRIPT_DIR            = os.path.dirname(os.path.abspath(__file__))
HTML_OUTPUT_FILE      = os.path.join(SCRIPT_DIR, "index.html")
HTML_JOBS_PLACEHOLDER = "<!-- JOB_POSTINGS -->"
JOBS_FILE             = os.path.join(SCRIPT_DIR, "jobs.txt")
JOB_SEPARATOR         = "---"

HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Job Postings</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>

    <header class="site-header">
        <div class="header-inner">
            <p class="publication-label">Communications</p>
            <h1 class="publication-name">We're Hiring</h1>
            <p class="publication-tagline">Come build something worth building.</p>
        </div>
    </header>

    <main class="container">
        <div class="postings-list">
            <!-- JOB_POSTINGS -->
        </div>
    </main>

    <footer class="site-footer">
        <p>Agentic 2x0 &mdash; Two Minds, One Voice &mdash; Discovery Piscine AI</p>
    </footer>

</body>
</html>
"""

def load_env() -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)
    candidates = [
        os.path.join(script_dir, ".env"),
        os.path.join(parent_dir, ".env"),
    ]
    filepath = None
    for candidate in candidates:
        if os.path.exists(candidate):
            filepath = candidate
            break
    if filepath is None:
        print("\n  [ERROR] .env file not found.\n")
        sys.exit(1)
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()

def get_api_key() -> str:
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key or key == "your_key_here":
        print("\n  [ERROR] GROQ_API_KEY is missing or invalid in .env.\n")
        sys.exit(1)
    return key

def call_ai(system_prompt: str, user_prompt: str) -> str:
    api_key = get_api_key()
    payload = json.dumps({
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": user_prompt.strip()},
        ],
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
    }).encode("utf-8")

    req = urllib.request.Request(
        GROQ_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "python-urllib/3",
        },
    )
    print("\n  Sending your prompt to the AI...")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"].strip()
    except urllib.error.HTTPError as e:
        print(f"\n  [ERROR] HTTP {e.code}: {e.read().decode('utf-8')}\n")
        sys.exit(1)
    except OSError:
        print("\n  [ERROR] Could not connect to api.groq.com.\n")
        sys.exit(1)
    print("  Response received.\n")
    return content

def load_jobs(filepath: str = JOBS_FILE) -> list:
    if not os.path.exists(filepath):
        print(f"\n  [ERROR] '{filepath}' not found.\n")
        sys.exit(1)
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    raw_chunks = re.split(r'^---$', content, flags=re.MULTILINE)
    jobs = []
    for chunk in raw_chunks:
        clean_lines = [l for l in chunk.split('\n') if not l.strip().startswith('#')]
        clean = '\n'.join(clean_lines).strip()
        if clean:
            jobs.append(clean)
    if not jobs:
        print(f"  [ERROR] No job briefs found in '{filepath}'.")
        sys.exit(1)
    return jobs

def generate_html(postings: list, html_file: str = HTML_OUTPUT_FILE) -> None:
    html_postings = []
    for i, posting_content in enumerate(postings, start=1):
        lines = posting_content.split("\n")
        formatted_lines = "\n".join(
            f"            <p>{line.strip()}</p>" if line.strip() else "            <br>"
            for line in lines
        )
        html_postings.append(
            f'        <div class="posting">\n'
            f'            <div class="posting-number">Position {i}</div>\n'
            f'{formatted_lines}\n'
            f'        </div>'
        )
    all_postings = "\n\n".join(html_postings)
    html = HTML_TEMPLATE.replace(HTML_JOBS_PLACEHOLDER, all_postings)
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  {len(postings)} posting(s) written to '{html_file}'.")
    print(f"  Open '{html_file}' in your browser to see the results.\n")

SYSTEM_PROMPT = """
You are a communications specialist writing job postings for a modern tech company.
Every posting must strictly follow this 4-part structure:
1. A compelling title that makes the role sound worth applying for.
2. A company pitch of 2 sentences maximum.
3. A structured, scannable requirements section using clean bullet points.
4. A closing sentence that gives the reader a clear reason to act now.

HIERARCHY RULE: Structure and scannability strictly take priority over creative style. If an engaging phrase breaks the 2-sentence pitch limit or makes the requirements less scannable, cut the style and preserve the clean ATS-friendly format.
Do not use markdown formatting like ** or ## because the output goes directly into HTML <p> tags.
"""

STYLE_REFERENCE = """
We don't just maintain systems; we build the backbone that keeps thousands of users moving without a hitch. Last year, when traffic spiked tenfold overnight, our engineers didn't panicÃ¢â‚¬â€they rewrote the rules on the fly. If you are the kind of person who looks at a messy data pipeline and sees a puzzle waiting to be solved, pull up a chair.
"""

USER_PROMPT_TEMPLATE = """
Here is the job brief to turn into a posting:

{job_brief}

Write the job posting following the exact 4-part structure and hierarchy rules in your system prompt, while matching the sharp, direct, and human voice of the style reference.
"""

if __name__ == "__main__":
    load_env()
    jobs = load_jobs()
    print(f"\n  Found {len(jobs)} job brief(s) in '{JOBS_FILE}'.")
    full_system_prompt = SYSTEM_PROMPT.strip() + "\n\nStyle reference:\n" + STYLE_REFERENCE.strip()
    print(f"  Processing job 1/{len(jobs)}...")
    user_prompt = USER_PROMPT_TEMPLATE.format(job_brief=jobs[0])
    result = call_ai(full_system_prompt, user_prompt)
    print()
    generate_html([result])