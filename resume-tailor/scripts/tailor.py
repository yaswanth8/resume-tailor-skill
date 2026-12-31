#!/usr/bin/env python3
"""Resume tailoring helpers. Standard library only; reads only the files you name.

  text   FILE                      plain text from .docx, .pdf, .md or .txt
  terms  --jd JD [--company X]     first-pass keyword list from a job post (edit it, then pass it to match)
  match  --jd JD --resume R [--source S ...] [--terms T]
                                   keyword coverage of a resume, and whether each missing term is in your background
  verify --source S [...] --check R [--check L ...] [--jd JD] [--company X]
                                   flags anything in R / L not backed by the sources: numbers, dates, years,
                                   titles, credentials, skills, and "led" where the source says "helped".
                                   Exit 1 if anything must be fixed.
  trim   FILE.md [--jd JD | --terms T] [--pages 1]
                                   which bullets to cut first to fit the page count; every role keeps one
  prep   --jd JD --source S [...] [--terms T]
                                   interview prep: your best proof for each thing the job asks for, and the gaps
  diff   --source S --resume R     change log: bullets kept, reworded, dropped and added
  docx   FILE.md -o OUT.docx       ATS-friendly Word file from the Markdown resume or cover letter
  lint   FILE.md                   ATS and readability check: standard headings, tables, images, weak openers,
                                   long bullets, first person, repeated verbs, mixed date formats, length
  gaps   JOBS.json                 gaps that repeat across tracked jobs (the dashboard's jobs docs): what to learn next
  rank   --source S [...] JD [JD ...]
                                   which of several job posts fits best: the match a truthful tailored resume could
                                   reach, required terms backed, real gaps, and a call (strong, worth it, stretch, skip)
  results JOBS.json                what tracked applications led to: replies and interviews by match score
  letter FILE.md [--company X] [--role R]
                                   cover-letter check: length, paragraphs, company and role named, cliches,
                                   too many sentences starting with "I", bullet lists
  linkedin FILE.md [--jd JD | --terms T] [--source S ...]
                                   LinkedIn headline and About check (## Headline / ## About sections): length limits,
                                   the hook before "see more", keywords present / in background / real gaps, cliches,
                                   a closing line that says what you're open to. Run verify on the same file too.

Add --md for a readable report instead of JSON (terms, match, verify, diff, lint, gaps, letter, linkedin, rank, results).
"""
import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

# ---------------------------------------------------------------- vocabulary

# canonical term -> other spellings. Matching treats them as the same skill.
SYN = {
    "javascript": ["js", "ecmascript", "es6"], "typescript": ["ts"], "kubernetes": ["k8s"],
    "postgresql": ["postgres", "psql"], "node.js": ["node", "nodejs", "node js"], "react": ["react.js", "reactjs", "react js"],
    "vue": ["vue.js", "vuejs"], "next.js": ["nextjs"], "aws": ["amazon web services"], "gcp": ["google cloud", "google cloud platform"],
    "azure": ["microsoft azure"], "ci/cd": ["cicd", "ci cd", "continuous integration", "continuous delivery", "continuous deployment"],
    "machine learning": ["ml"], "artificial intelligence": ["ai"], "rest": ["restful", "rest api", "rest apis", "restful api", "restful apis", "restful services"],
    "microservices": ["microservice", "micro-services", "micro services", "microservice architecture"], "spring boot": ["springboot"],
    "c#": ["csharp", "c sharp"], ".net": ["dotnet", ".net core", "asp.net"], "sql server": ["mssql", "ms sql", "microsoft sql server"],
    "golang": ["go lang"], "ux": ["user experience"], "ui": ["user interface"], "power bi": ["powerbi"],
    "excel": ["microsoft excel", "ms excel"], "salesforce": ["sfdc"], "crm": ["customer relationship management"],
    "seo": ["search engine optimization"], "sem": ["search engine marketing"], "kpi": ["kpis", "key performance indicators"],
    "okr": ["okrs", "objectives and key results"], "tdd": ["test-driven development", "test driven development"],
    "iac": ["infrastructure as code"], "llm": ["llms", "large language models", "large language model"], "nlp": ["natural language processing"],
    "a/b testing": ["ab testing", "a/b tests", "split testing"], "etl": ["elt"], "gitlab": ["gitlab ci"], "github actions": ["gh actions"],
    "graphql": ["graph ql"], "mongodb": ["mongo"], "elasticsearch": ["elastic search", "opensearch"], "rabbitmq": ["rabbit mq"],
    "pl/sql": ["plsql"], "html": ["html5"], "css": ["css3"], "oauth": ["oauth2", "oauth 2.0"], "jwt": ["json web tokens", "json web token"],
    "project management": ["managing projects"], "stakeholder management": ["managing stakeholders"],
    "cross-functional": ["cross functional", "crossfunctional"], "sre": ["site reliability", "site reliability engineering"],
}
VARIANT = {}
for _c, _vs in SYN.items():
    VARIANT[_c] = _c
    for _v in _vs:
        VARIANT.setdefault(_v, _c)

# Having the key implies the value: a PostgreSQL user knows SQL. Used only for "in your background", never to add text.
IMPLIES = {
    "sql": ["postgresql", "mysql", "oracle", "sql server", "db2", "sqlite", "pl/sql", "snowflake", "bigquery", "redshift"],
    "ci/cd": ["jenkins", "github actions", "gitlab", "circleci", "azure devops", "argo cd"],
    "iac": ["terraform", "cloudformation", "pulumi", "ansible"],
    "event streaming": ["kafka", "kinesis", "pulsar"], "event-driven": ["kafka", "rabbitmq", "sqs", "sns", "event streaming"],
    "cloud": ["aws", "azure", "gcp"], "containers": ["docker", "kubernetes", "openshift"],
    "observability": ["grafana", "prometheus", "datadog", "splunk", "new relic", "dynatrace"],
}

# Known skills, tech and business. Found in a job post even when lower-case or at the start of a line.
VOCAB = set(SYN) | set("""
python java javascript typescript golang rust c++ ruby php scala kotlin swift objective-c matlab perl bash powershell sql nosql
react angular vue svelte node.js express django flask fastapi spring hibernate jpa rails laravel .net jquery redux html css sass
tailwind webpack vite graphql grpc rest soap docker kubernetes openshift helm terraform ansible puppet jenkins git github gitlab
bitbucket linux unix aws azure gcp ec2 s3 lambda dynamodb rds cloudformation cloudwatch eks ecs sqs sns kafka rabbitmq activemq
redis memcached elasticsearch mongodb cassandra mysql postgresql oracle db2 sqlite snowflake bigquery redshift databricks spark
pyspark hadoop hive airflow dbt etl tableau looker excel mixpanel amplitude pandas numpy scikit-learn tensorflow pytorch keras
llm nlp statistics junit mockito pytest jest cypress selenium playwright cucumber testng postman jmeter sonarqube prometheus
grafana datadog splunk dynatrace kibana pagerduty jira confluence figma photoshop illustrator indesign canva notion asana salesforce
hubspot marketo zendesk servicenow workday sap netsuite quickbooks agile scrum kanban waterfall itil pmp microservices serverless
devops sre ci/cd tdd bdd iac oauth jwt saml sso encryption iam hipaa gdpr pci sox ccpa seo sem ppc copywriting forecasting
budgeting accounting gaap ifrs fp&a auditing reconciliation dashboards crm negotiation leadership mentoring coaching
cross-functional troubleshooting on-call ios android flutter accessibility wcag ux ui wireframing prototyping event-driven
""".split()) | {
    "spring cloud", "spring security", "spring mvc", "rest api", "code review", "react native", "adobe photoshop", "github actions",
    "new relic", "google analytics", "objective-c", "lean six sigma",
    "spring boot", "spring cloud", "spring security", "spring mvc", "sql server", "power bi", "google analytics", "new relic", "computer vision",
    "deep learning", "machine learning", "data science", "event-driven architecture", "distributed systems", "system design", "six sigma",
    "soc 2", "a/b testing", "content marketing", "email marketing", "social media marketing", "brand strategy", "financial modeling",
    "project management", "product management", "program management", "stakeholder management", "change management", "risk management",
    "vendor management", "data analysis", "data visualization", "data modeling", "data engineering", "data pipelines", "data governance",
    "customer success", "account management", "lead generation", "business development", "sales operations", "public speaking",
    "unit testing", "integration testing", "test automation", "performance tuning", "production support", "incident management",
    "responsive design", "user research", "infrastructure as code", "event streaming", "pci dss", "machine learning",
}

STOP = set("""
a an and or the of to in on for with by at from as is are be been being was were will would can could should may might must shall
this that these those it its our your their his her we you they i me my us them who whom which what when where why how all any each
every both few more most other some such no nor not only own same so than too very just also into over under about above below up down
out off again further then once here there per via within without across through during before after while if because until upon
etc eg e.g ie i.e vs including include includes plus well able new using use used make made get help
""".split())
GENERIC = set("""
experience experiences experienced team teams work works working ability abilities strong excellent good great solid proven demonstrated
knowledge skill skills year years role roles candidate candidates company companies job jobs position positions responsibility
responsibilities requirement requirements qualification qualifications preferred required minimum basic desired bonus nice ideal ideally
understanding familiarity proficiency proficient expertise expert hands-on hands background degree equivalent related field fields
build building builds develop developing development design designing designs support supporting maintain maintaining ensure ensuring
environment environments opportunity opportunities benefits benefit salary pay compensation range location remote hybrid onsite office
time full part day days week weeks month months people person customers customer clients client business businesses world industry
high quality level levels best practices practice solutions solution products product services service systems system tools tool
technology technologies technical platform platforms applications application software features feature projects project
we're you'll you're we'll who's what's join looking seeking hiring mission culture values value growth impact
senior junior mid lead principal staff engineer engineers developer developers manager managers analyst specialist associate director
ability communicate collaborate collaborating collaboration partner partners partnering drive driving own owning deliver delivering
key core critical complex large scale scalable highly fast-paced dynamic passionate motivated self-starter detail-oriented
written verbal one two three four five six seven eight nine ten first etc yes about overview summary description duties
equal employer status race color religion sex gender national origin disability veteran age sexual orientation identity
january february march april may june july august september october november december present current
monday tuesday wednesday thursday friday
""".split())
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
SKIP_LINE = re.compile(r"(equal opportunity|eeo|e-verify|salary|pay range|compensation|benefits|401\(?k|pto|paid time off|accommodation|"
                       r"located in|headquarter|our office|apply now|privacy|\$\d)", re.I)
REQ_HEAD = re.compile(r"(requirement|qualification|must have|must-have|what you(?:'ll)? (?:need|bring)|you have|you bring|skills|who you are|"
                      r"basic|minimum|required|we're looking for|we are looking for|ideal candidate|experience)", re.I)
PREF_HEAD = re.compile(r"(prefer|nice to have|nice-to-have|bonus|a plus|desired|good to have|extra credit|ideally)", re.I)
OTHER_HEAD = re.compile(r"(about (?:us|the company|the team|the role|you)|who we are|benefits|perks|what we offer|compensation|our values|"
                        r"responsibilit|what you(?:'ll)? do|the role|day to day|duties)", re.I)
_STATES = ("AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|"
           "TN|TX|UT|VT|VA|WA|WV|WI|WY|DC|ON|BC|QC|AB|UK")
PLACE = re.compile(r"\b[A-Z][a-z]+(?: [A-Z][a-z]+)?, (?:" + _STATES + r")\b|\((?:[Rr]emote|[Hh]ybrid|[Oo]n-?[Ss]ite)\)")
TECH_TOKEN = re.compile(r"(?<![\w])([A-Za-z][A-Za-z0-9]*(?:[./+#&-][A-Za-z0-9+#]+)*[+#]*)")


def norm(s):
    s = s.replace("’", "'").replace("–", "-").replace("—", "-").replace("‐", "-").replace(" ", " ")
    return re.sub(r"\s+", " ", s.lower())


def canon(term):
    t = norm(term).strip(" .,:;()")
    return VARIANT.get(t, t)


def variants(term):
    c = canon(term)
    vs = {c, *SYN.get(c, [])}
    vs |= {v for v, k in VARIANT.items() if k == c}
    out = set()
    for v in vs:
        out.add(v)
        if re.fullmatch(r"[a-z][a-z -]*[a-z]", v) and not v.endswith("s"):
            out.add(v + "s")
        if re.fullmatch(r"[a-z]{4,}ing", v):  # mentoring ~ mentored, mentor
            base = v[:-3]
            out |= {base, base + "ed", base + "s", base + "e", base + "es", base + "ed".replace("ee", "e")}
    return out


def _pattern(v):
    body = re.escape(v).replace(r"\ ", r"[\s-]+").replace(r"\-", r"[\s-]?")
    return r"(?<![a-z0-9+#])" + body + r"(?![a-z0-9+#]|\.[a-z0-9])"


def count_in(term, text_norm):
    return sum(len(re.findall(_pattern(v), text_norm)) for v in variants(term))


def present(term, text_norm):
    return any(re.search(_pattern(v), text_norm) for v in variants(term))


# ---------------------------------------------------------------- text extraction

def docx_text(path):
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    import xml.etree.ElementTree as ET
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    lines = []
    for p in root.iter(ns + "p"):
        parts = []
        for node in p.iter():
            if node.tag == ns + "t" and node.text:
                parts.append(node.text)
            elif node.tag in (ns + "tab",):
                parts.append("\t")
            elif node.tag in (ns + "br", ns + "cr"):
                parts.append("\n")
        text = "".join(parts).strip()
        ppr = p.find(ns + "pPr")
        bullet = ppr is not None and ppr.find(ns + "numPr") is not None
        style = ppr.find(ns + "pStyle") if ppr is not None else None
        sname = (style.get(ns + "val") or "") if style is not None else ""
        if not text:
            lines.append("")
            continue
        if sname.lower().startswith("title"):
            text = "# " + text
        elif sname.lower().startswith("heading"):
            lvl = re.sub(r"\D", "", sname) or "1"
            text = "#" * min(int(lvl) + 1, 4) + " " + text.replace("\t", " | ")
        elif bullet or "list" in sname.lower():
            text = "- " + text
        lines.append(text)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"


def pdf_text(path):
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
    try:
        import pypdf  # optional
        return "\n".join(page.extract_text() or "" for page in pypdf.PdfReader(str(path)).pages)
    except Exception:
        pass
    sys.exit("Can't read this PDF here (no pdftotext or pypdf). Read it with your own file tools, or ask for a .docx or pasted text.")


def read_any(path):
    p = Path(path)
    suf = p.suffix.lower()
    if suf == ".docx":
        return docx_text(p)
    if suf == ".pdf":
        return pdf_text(p)
    if suf in (".doc", ".rtf", ".odt", ".pages"):
        sys.exit(f"{suf} isn't supported: save it as .docx or PDF, or paste the text.")
    return p.read_text(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------- job post terms

def _section_mode(line, mode):
    s = line.strip().strip("#*:_ ").strip()
    looks_head = (line.lstrip().startswith("#") or s.endswith(":") or line.strip().endswith(":") or
                  (len(s) < 60 and not re.search(r"[.;]$", s) and len(s.split()) <= 7 and not line.lstrip().startswith(("-", "*", "•"))))
    if not looks_head:
        return mode, False
    if PREF_HEAD.search(s):
        return "preferred", True
    if OTHER_HEAD.search(s):
        return "other", True
    if REQ_HEAD.search(s):
        return "required", True
    return mode, False


def extract_terms(jd, company=None, limit=40):
    """First-pass list of the skills, tools and domain phrases a job post asks for."""
    skip_words = set(norm(company or "").replace(",", " ").split()) - STOP
    found = {}  # canon -> {"weight": str, "count": int, "label": str}
    rank = {"required": 3, "mentioned": 2, "preferred": 1}
    mode = "mentioned"
    lines = jd.splitlines()
    # bigram counts for repeated domain phrases
    bigrams = {}
    for line in lines:
        words = re.findall(r"[a-z][a-z-]+", norm(line))
        for a, b in zip(words, words[1:]):
            if a in STOP or b in STOP or a in GENERIC or b in GENERIC or len(a) < 3 or len(b) < 3:
                continue
            bigrams[f"{a} {b}"] = bigrams.get(f"{a} {b}", 0) + 1

    def add(term, label, weight):
        c = canon(term)
        if not c or c in STOP or c in GENERIC or len(c) < 2 or c in skip_words or c.isdigit():
            return
        if any(w in skip_words for w in c.split()) and c not in VOCAB:
            return
        e = found.setdefault(c, {"term": c, "label": label, "weight": weight, "count": 0})
        e["count"] += 1
        if rank[weight] > rank[e["weight"]]:
            e["weight"] = weight

    for raw in lines:
        if not raw.strip():
            continue
        mode, is_head = _section_mode(raw, mode)
        if is_head:
            continue
        if SKIP_LINE.search(raw) or PLACE.search(raw):
            continue
        weight = {"required": "required", "preferred": "preferred", "other": "mentioned"}.get(mode, "mentioned")
        if PREF_HEAD.search(raw):
            weight = "preferred"
        elif re.search(r"\b(required|must|minimum)\b", raw, re.I):
            weight = "required"
        low = norm(raw)
        # 1. vocabulary terms and their spellings
        for v in sorted(VARIANT.keys() | VOCAB, key=len, reverse=True):
            if len(v) <= 1:
                continue
            if v in ("go", "r", "c", "ai", "ui", "ts", "js", "ml") and not re.search(r"(?<![\w])" + re.escape(v.upper() if v != "go" else "Go") + r"(?![\w])", raw):
                continue  # short ones only when written in capitals (Go, R, C, AI ...)
            if re.search(_pattern(v), low):
                add(v, canon(v), weight)
        # 2. tech-looking tokens and mid-sentence proper nouns (tools, platforms, certifications)
        text = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", raw)
        for m in TECH_TOKEN.finditer(text):
            tok = m.group(1).strip(".-&")
            start = m.start(1)
            before = text[:start].rstrip()
            initial = not before or before.endswith((".", ":", "!", "?", ";", "(", "•", "-"))
            techy = bool(re.search(r"[0-9.+#/]", tok[1:])) or (sum(ch.isupper() for ch in tok) >= 2 and len(tok) <= 12) or tok in ("Go", "R", "C")
            proper = tok[0].isupper() and not initial and len(tok) > 2
            if (techy or proper) and norm(tok) not in GENERIC and norm(tok) not in STOP:
                # join consecutive capitalised words: "Google Analytics", "Adobe Creative Cloud"
                nxt = re.match(r"((?:\s+[A-Z][a-z][A-Za-z0-9]*){1,2})(?![/\w])", text[m.end(1):])
                if nxt and proper and not techy:
                    phrase = tok + nxt.group(1)
                    if all(norm(w) not in GENERIC for w in phrase.split()[1:]):
                        tok = phrase
                add(tok, tok, weight)
    for bg, n in bigrams.items():
        if n >= 2 and canon(bg) not in found:
            found[canon(bg)] = {"term": canon(bg), "label": bg, "weight": "mentioned", "count": n}
    # drop words that only ever appear inside a longer found phrase ("dss" in "pci dss", "spring" in "spring boot")
    jd_n = norm(jd)
    for k in list(found):
        longer = [o for o in found if o != k and re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", o)]
        if longer:
            rest = jd_n
            for o in sorted(longer, key=len, reverse=True):
                for v in variants(o):
                    rest = re.sub(_pattern(v), " ", rest)
            if not present(k, rest):
                found.pop(k, None)
    terms = sorted(found.values(), key=lambda e: (-rank[e["weight"]], -e["count"], e["term"]))
    return terms[:limit]


def read_terms_file(text):
    """One term per line. Prefix ! for required, ? for preferred; # starts a comment."""
    out = []
    for line in text.splitlines():
        line = line.split(" #")[0].strip()
        if not line or line.startswith("#"):
            continue
        w = "mentioned"
        if line[0] == "!":
            w, line = "required", line[1:].strip()
        elif line[0] == "?":
            w, line = "preferred", line[1:].strip()
        out.append({"term": canon(line), "label": line, "weight": w, "count": 1})
    return out


WEIGHT = {"required": 3, "mentioned": 1.5, "preferred": 1}


def coverage(terms, resume_norm, source_norm=None):
    total = got = 0.0
    rows = []
    for t in terms:
        w = WEIGHT[t["weight"]]
        hit = present(t["term"], resume_norm)
        bg = source_norm if source_norm is not None else resume_norm
        src = hit or present(t["term"], bg)
        via = None
        if not src:
            via = next((k for k in IMPLIES.get(t["term"], []) if present(k, bg)), None)
            src = via is not None
        total += w
        got += w if hit else 0
        rows.append({**t, "inResume": hit, "inBackground": src, **({"impliedBy": via} if via else {})})
    score = round(100 * got / total) if total else 0
    req = [r for r in rows if r["weight"] == "required"]
    return {
        "score": score,
        "required": {"matched": sum(r["inResume"] for r in req), "of": len(req)},
        "missingButInBackground": [r["label"] for r in rows if not r["inResume"] and r["inBackground"]],
        "gaps": [r["label"] for r in rows if not r["inBackground"]],
        "terms": rows,
    }


# ---------------------------------------------------------------- verification

NUM = re.compile(r"(?<![A-Za-z0-9.])(\$?\d[\d,]*(?:\.\d+)?)(\s?(?:%|percent\b|[kKmMbB]\b|x\b|\+|(?:thousand|million|billion)\b)?)")
YEARS = re.compile(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\b", re.I)
MONTH_YEAR = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s*[ ,'/-]?\s*((?:19|20)\d{2})\b", re.I)
NUM_MONTH = re.compile(r"\b(0?[1-9]|1[0-2])/((?:19|20)\d{2})\b")
# M.S. / B.S. need the dots, "MSc"/"BSc", or "MS in": a bare "ms" is milliseconds ("900 ms").
CRED = re.compile(r"\b(certif|certified|license|licensed|degree|bachelor|master|b\.s\.c?|m\.s\.c?|bsc\b|msc\b|[bm]s (?:in|degree)\b|b\.?tech|m\.?tech|mba|ph\.?d|associate's|diploma|"
                  r"cpa|pmp|cfa|clearance)", re.I)


def _num_key(raw, suffix):
    n = raw.replace("$", "").replace(",", "")
    try:
        v = float(n)
    except ValueError:
        return None
    s = suffix.strip().lower()
    s = {"percent": "%", "thousand": "k", "million": "m", "billion": "b"}.get(s, s)
    mult = {"k": 1e3, "m": 1e6, "b": 1e9}.get(s, 1)
    if s in ("k", "m", "b", "+", "x"):
        s = ""
    return (round(v * mult, 4), "%" if s == "%" else "")


def _next_word(text, end):
    m = re.match(r"[\s%+x$-]*([A-Za-z]+)", text[end:])
    return m.group(1).lower().rstrip("s") if m else ""


def numbers(text):
    """{(value, '%' or ''): set of words that follow it}"""
    keys = {}
    for m in NUM.finditer(text):
        k = _num_key(m.group(1), m.group(2) or "")
        if k:
            keys.setdefault(k, set()).add(_next_word(text, m.end()))
    return keys


def month_years(text):
    out = {(MONTHS[m.group(1).lower()[:3]], int(m.group(2))) for m in MONTH_YEAR.finditer(text)}
    out |= {(int(m.group(1)), int(m.group(2))) for m in NUM_MONTH.finditer(text)}
    return out


def _lines(text):
    for i, line in enumerate(text.splitlines(), 1):
        if line.strip():
            yield i, line


def is_role_line(line):
    s = line.strip()
    return s.startswith("###") or (("|" in s or " - " in s or "–" in s) and bool(MONTH_YEAR.search(s) or re.search(r"\b(19|20)\d{2}\b", s))
                                   and not s.lstrip().startswith(("-", "*", "•")))


HEADING = re.compile(r"^#{1,3}\s*(headline|about|summary|skills|experience|education|featured|certifications|projects)\s*$", re.I)


LEAD = re.compile(r"\b(led|lead(?:ing)?|manag(?:ed|ing)|own(?:ed|ing)|direct(?:ed|ing)|head(?:ed|ing)|spearhead(?:ed|ing)|architect(?:ed|ing)|"
                  r"pioneer(?:ed|ing)|oversaw|supervis(?:ed|ing)|founded|orchestrat(?:ed|ing)|championed)\b", re.I)
SUPPORT = re.compile(r"\b(help(?:ed|ing)?|assist(?:ed|ing)?|support(?:ed|ing)|contribut(?:ed|ing)|participat(?:ed|ing)|worked (?:with|on|alongside)|"
                     r"part of|involved in|collaborat(?:ed|ing)|shadow(?:ed|ing))\b", re.I)


def ownership(line, source_bullets):
    """A claim to have led something, against the closest line in the background. Returns (what, severity) or None."""
    claim = LEAD.search(line)
    if not claim:
        return None
    toks = lambda s: {w for w in re.findall(r"[a-z0-9][a-z0-9+#.]*", norm(s)) if w not in STOP and len(w) > 2}
    mine = toks(LEAD.sub(" ", line))
    if not mine:
        return None
    score, best = max(((len(mine & toks(b)) / len(mine), b) for b in source_bullets), default=(0, ""))
    if score < 0.4 or LEAD.search(best):
        return None
    if SUPPORT.search(best):
        return f"'{claim.group(0)}' says more than your background, which says '{SUPPORT.search(best).group(0)}'", "fix"
    return f"'{claim.group(0)}' isn't how your background puts it: keep it only if you did lead this", "check"


def verify(sources, checks, jd="", company=None):
    src_lines = [l for s in sources for l in bullets(s) + [x for x in re.split(r"(?<=[.!?])\s+|\n", s) if len(x) > 20]]
    src = "\n".join(sources)
    src_n = norm(src)
    src_words = set(re.findall(r"[a-z0-9][a-z0-9+#.'&/-]*", src_n))
    src_nums = numbers(src)
    src_years = [float(m.group(1)) for m in YEARS.finditer(src)]
    max_years = max(src_years) if src_years else 0
    src_my = month_years(src)
    jd_n = norm(jd)
    jd_nums = numbers(jd) if jd else set()
    company_words = set(norm(company or "").split())
    flags, implied = [], {}

    def flag(doc, ln, kind, what, line, severity="fix"):
        flags.append({"file": doc, "line": ln, "kind": kind, "what": what, "text": line.strip()[:160], "severity": severity})

    for name, text, is_letter in checks:
        for ln, line in _lines(text):
            if HEADING.match(line):
                continue  # a section heading such as "## About" in a LinkedIn draft
            low = norm(line)
            # years of experience
            claimed = [(float(m.group(1)), m.span()) for m in YEARS.finditer(line)]
            for y, _ in claimed:
                if y > max_years:
                    flag(name, ln, "years", f"{y:g} years is more than your background states ({max_years:g} at most)" if max_years
                         else f"{y:g} years isn't stated anywhere in your background", line)
            year_spans = [sp for _, sp in claimed]
            if not is_role_line(line):
                own = ownership(line, src_lines)
                if own:
                    flag(name, ln, "ownership", own[0], line, own[1])
            # numbers and metrics
            for m in NUM.finditer(line):
                if any(a <= m.start() < b for a, b in year_spans):
                    continue
                k = _num_key(m.group(1), m.group(2) or "")
                if not k:
                    continue
                if k in src_nums:
                    nw = _next_word(line, m.end())
                    if not nw or nw in src_nums[k] or k[1] == "%" or len(src_nums[k] - {""}) == 0:
                        continue
                    flag(name, ln, "number", f"{m.group(0).strip()} {nw} isn't how your background uses {m.group(0).strip()} "
                         f"({', '.join(sorted(w for w in src_nums[k] if w)) or 'alone'}): check it describes the same thing", line, "check")
                    continue
                if 1900 <= k[0] <= 2100 and k[1] == "" and MONTH_YEAR.search(line):
                    continue  # handled by the date check
                before = line[:m.start()]
                if re.search(r"[A-Za-z]$", before):
                    continue  # part of a name like S3, EC2, Web3
                if is_letter and k in jd_nums:
                    flag(name, ln, "number", f"{m.group(0).strip()} comes from the job post: fine about the company, never as your own result", line, "check")
                    continue
                flag(name, ln, "number", f"{m.group(0).strip()} isn't in your background", line)
            # dates
            for my in month_years(line):
                if my not in src_my:
                    flag(name, ln, "date", f"{my[0]:02d}/{my[1]} isn't a date in your background", line)
            # role titles and credentials: every real word must come from the background
            if (not is_letter and is_role_line(line)) or CRED.search(line):
                kind = "credential" if CRED.search(line) else "title"
                words = [w for w in re.findall(r"[a-z][a-z+#.'&/-]*", low.replace("###", "")) if w not in STOP and len(w) > 2]
                missing = [w for w in words if w.strip(".'") not in src_words and w.rstrip("s") not in src_words
                           and w not in company_words and not present(w, src_n) and w not in MONTHS and w[:3] not in MONTHS]
                if is_letter and kind == "credential":
                    missing = [w for w in missing if w not in jd_n]
                if missing:
                    flag(name, ln, kind, "not in your background: " + ", ".join(dict.fromkeys(missing)), line)
            # skills and tools
            for t in extract_terms(line, company=company, limit=99):
                term = t["term"]
                if present(term, src_n) or term in company_words:
                    continue
                via = next((k for k in IMPLIES.get(term, []) if present(k, src_n)), None)
                if via:
                    implied.setdefault(t["label"], via)
                    continue
                if all(w in src_words or w in GENERIC or w in STOP for w in term.split()) and term not in VOCAB and term not in SYN:
                    continue  # ordinary words already used in the background
                if jd and present(term, jd_n):
                    if is_letter:
                        flag(name, ln, "skill", f"'{t['label']}' is from the job post, not your background: mention it only as their need, never as your experience", line, "check")
                    else:
                        flag(name, ln, "skill", f"'{t['label']}' is from the job post but not in your background", line)
                else:
                    flag(name, ln, "skill", f"'{t['label']}' isn't in your background", line, "fix" if (term in VOCAB or term in SYN) else "check")
    seen, out = set(), []
    for f in flags:
        key = (f["file"], f["line"], f["kind"], f["what"])
        if key not in seen:
            seen.add(key)
            out.append(f)
    return {"ok": not any(f["severity"] == "fix" for f in out), "fix": sum(f["severity"] == "fix" for f in out),
            "check": sum(f["severity"] == "check" for f in out), "flags": out,
            "implied": [f"{k} (from {v})" for k, v in implied.items()]}


# ---------------------------------------------------------------- change log

def bullets(text):
    out = []
    for line in text.splitlines():
        m = re.match(r"\s*(?:[-*•▪●]|\d+[.)])\s+(.*\S)", line)
        if m and len(m.group(1)) > 15:
            out.append(re.sub(r"\*\*|__", "", m.group(1)))
    return out


def sections(text):
    return [re.sub(r"^#+\s*", "", l).strip() for l in text.splitlines() if re.match(r"^#{2}\s", l) or
            (l.strip().isupper() and 3 < len(l.strip()) < 40)]


def change_log(source, tailored):
    a, b = bullets(source), bullets(tailored)
    used, rows = set(), []
    for tb in b:
        best, score = None, 0.0
        for i, sb in enumerate(a):
            if i in used:
                continue
            r = difflib.SequenceMatcher(None, norm(sb), norm(tb)).ratio()
            if r > score:
                best, score = i, r
        if best is not None and score >= 0.97:
            used.add(best)
            rows.append({"change": "kept", "after": tb})
        elif best is not None and score >= 0.45:
            used.add(best)
            rows.append({"change": "reworded", "before": a[best], "after": tb, "similarity": round(score, 2)})
        else:
            rows.append({"change": "new", "after": tb})
    dropped = [a[i] for i in range(len(a)) if i not in used]
    return {
        "kept": sum(r["change"] == "kept" for r in rows),
        "reworded": [r for r in rows if r["change"] == "reworded"],
        "new": [r["after"] for r in rows if r["change"] == "new"],
        "dropped": dropped,
        "sectionsBefore": sections(source), "sectionsAfter": sections(tailored),
    }


# ---------------------------------------------------------------- docx writer

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def _runs(text):
    out = []
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if not part:
            continue
        part = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", part)
        rpr = "<w:rPr><w:b/></w:rPr>" if i % 2 else ""
        out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def _p(text, style=None, extra=""):
    sty = '<w:pStyle w:val="%s"/>' % style if style else ""
    ppr = "<w:pPr>" + sty + extra + "</w:pPr>" if (style or extra) else ""
    return f"<w:p>{ppr}{_runs(text)}</w:p>"


def md_to_docx(md, out, title="Resume", font="Calibri"):
    body = []
    after_title = False
    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip():
            after_title = False
            continue
        if line.startswith("# "):
            body.append(_p(line[2:].strip(), "Title"))
            after_title = True
        elif line.startswith("## "):
            body.append(_p(line[3:].strip(), "Heading1"))
        elif line.startswith("### "):
            parts = [s.strip() for s in line[4:].split("|")]
            if len(parts) > 1:
                left = " | ".join(parts[:-1])
                body.append(f'<w:p><w:pPr><w:pStyle w:val="Heading2"/><w:tabs><w:tab w:val="right" w:pos="10080"/></w:tabs></w:pPr>'
                            f'{_runs(left)}<w:r><w:tab/><w:t xml:space="preserve">{escape(parts[-1])}</w:t></w:r></w:p>')
            else:
                body.append(_p(parts[0], "Heading2"))
        elif re.match(r"\s*[-*•]\s+", line):
            body.append(_p(re.sub(r"^\s*[-*•]\s+", "", line), "ListBullet",
                           '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'))
        elif after_title:
            body.append(_p(line.strip(), "Contact"))
        else:
            body.append(_p(line.strip()))
    sect = ('<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="864" w:right="1080" w:bottom="864" w:left="1080" '
            'w:header="432" w:footer="432" w:gutter="0"/></w:sectPr>')
    doc = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document {W}><w:body>{"".join(body)}{sect}</w:body></w:document>'
    styles = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles {W}>
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}" w:eastAsia="{font}"/><w:sz w:val="21"/><w:szCs w:val="21"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="80" w:line="252" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:jc w:val="center"/><w:spacing w:after="40"/></w:pPr><w:rPr><w:b/><w:sz w:val="34"/><w:szCs w:val="34"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Contact"><w:name w:val="Contact"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/><w:spacing w:after="40"/></w:pPr><w:rPr><w:sz w:val="19"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="60"/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="808080"/></w:pBdr><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:caps/><w:sz w:val="23"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="40"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="ListBullet"><w:name w:val="List Bullet"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="40"/><w:ind w:left="360" w:hanging="270"/></w:pPr></w:style>
</w:styles>'''
    numbering = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering {W}><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="360" w:hanging="270"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>'''
    ctypes = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>'''
    rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>'''
    doc_rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>'''
    core = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{escape(title)}</dc:title><dc:creator>{escape(title.split(" - ")[0])}</dc:creator></cp:coreProperties>'''
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in [("[Content_Types].xml", ctypes), ("_rels/.rels", rels), ("word/document.xml", doc),
                           ("word/styles.xml", styles), ("word/numbering.xml", numbering), ("word/_rels/document.xml.rels", doc_rels),
                           ("docProps/core.xml", core)]:
            z.writestr(zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)), data)
    return out


# ---------------------------------------------------------------- reports

def md_match(r, before=None):
    lines = [f"Keyword match: {r['score']}%" + (f" (was {before}%)" if before is not None else "") +
             f", required {r['required']['matched']}/{r['required']['of']}", "",
             "| Term | Asked as | On resume | In your background |", "|---|---|---|---|"]
    for t in r["terms"]:
        bg = f"yes (via {t['impliedBy']})" if t.get("impliedBy") else "yes" if t["inBackground"] else "NO"
        lines.append(f"| {t['label']} | {t['weight']} | {'yes' if t['inResume'] else 'no'} | {bg} |")
    if r["missingButInBackground"]:
        lines += ["", "In your background but not on this resume: " + ", ".join(r["missingButInBackground"])]
    if r["gaps"]:
        lines += ["", "Real gaps (not in your background, do not add): " + ", ".join(r["gaps"])]
    return "\n".join(lines)


def md_verify(r):
    imp = ["", "Worded from your background (keep only if accurate): " + ", ".join(r["implied"])] if r.get("implied") else []
    if not r["flags"]:
        return "Verified: every number, date, title, credential, skill and 'led' is backed by your background." + "\n".join(imp)
    lines = [f"{r['fix']} to fix, {r['check']} to check"] + imp + [""]
    for f in r["flags"]:
        lines.append(f"- [{f['severity']}] {f['file']}:{f['line']} {f['kind']}: {f['what']}\n  > {f['text']}")
    return "\n".join(lines)


def md_diff(r):
    out = [f"Kept {r['kept']}, reworded {len(r['reworded'])}, new {len(r['new'])}, dropped {len(r['dropped'])}"]
    if r["sectionsBefore"] != r["sectionsAfter"]:
        out.append(f"Sections: {' > '.join(r['sectionsBefore'])}  ->  {' > '.join(r['sectionsAfter'])}")
    for x in r["reworded"]:
        out.append(f"- reworded: {x['before']}\n  -> {x['after']}")
    for x in r["new"]:
        out.append(f"- new (must be backed by your background): {x}")
    for x in r["dropped"]:
        out.append(f"- dropped: {x}")
    return "\n".join(out)


# ---------------------------------------------------------------- ATS lint

WEAK_OPENERS = ["responsible for", "helped", "worked on", "assisted", "involved in", "participated in", "tasked with",
                "duties included", "in charge of", "handled"]
STANDARD = {"experience": ["experience", "employment", "work history", "professional experience"],
            "education": ["education"], "skills": ["skills", "technical skills", "core skills", "technologies"]}


def lint(md):
    """ATS and readability checks on a Markdown resume. Never about content truth (that is verify)."""
    issues = []
    lines = md.splitlines()
    heads = [norm(re.sub(r"^#+\s*", "", l)) for l in lines if re.match(r"^#{2,3}\s", l)]
    for key, names in STANDARD.items():
        if not any(any(n in h for n in names) for h in heads):
            issues.append({"kind": "section", "severity": "fix", "what": f"no standard '{key.title()}' heading; ATS parsers look for it"})
    if any(re.match(r"^\s*\|.*\|\s*$", l) for l in lines):
        issues.append({"kind": "table", "severity": "fix", "what": "tables or columns: many ATS read them out of order; use plain bullets"})
    if re.search(r"!\[[^\]]*\]\(", md):
        issues.append({"kind": "image", "severity": "fix", "what": "images or icons are invisible to ATS; remove them"})
    bl = bullets(md)
    starts = {}
    for b in bl:
        low = b.lower()
        opener = next((w for w in WEAK_OPENERS if low.startswith(w)), None)
        if opener:
            issues.append({"kind": "weak-opener", "severity": "check", "what": f"starts with '{opener}': lead with what you did", "text": b[:90]})
        if len(b) > 240:
            issues.append({"kind": "long-bullet", "severity": "check", "what": f"{len(b)} characters (about 3+ lines): split or trim", "text": b[:90]})
        if re.search(r"\b(I|me|my)\b", b):
            issues.append({"kind": "first-person", "severity": "check", "what": "drop I / my in bullets", "text": b[:90]})
        first = low.split(" ", 1)[0] if low else ""
        starts[first] = starts.get(first, 0) + 1
    for verb, n in starts.items():
        if n >= 3 and len(verb) > 2:
            issues.append({"kind": "repeated-verb", "severity": "check", "what": f"{n} bullets start with '{verb}'; vary the verbs"})
    with_num = sum(1 for b in bl if re.search(r"\d", b))
    words = len(re.findall(r"\w+", md))
    pages = round(words / 550, 1)
    dates = set()
    for l in lines:
        if is_role_line(l):
            if re.search(r"\b[A-Z][a-z]{2,8}\.? \d{4}", l):
                dates.add("MonYYYY")
            if re.search(r"\b\d{1,2}/\d{4}", l):
                dates.add("MM/YYYY")
    if len(dates) > 1:
        issues.append({"kind": "dates", "severity": "check", "what": "dates are written in more than one format; pick one"})
    return {"ok": not any(i["severity"] == "fix" for i in issues), "issues": issues,
            "stats": {"bullets": len(bl), "withNumbers": with_num, "words": words, "pagesApprox": pages}}


def md_lint(r):
    st = r["stats"]
    head = (f"{st['bullets']} bullets, {st['withNumbers']} with a number; about {st['pagesApprox']} pages ({st['words']} words).")
    if not r["issues"]:
        return "ATS check: clean. " + head
    return "\n".join([f"ATS check: {sum(i['severity'] == 'fix' for i in r['issues'])} to fix, "
                      f"{sum(i['severity'] == 'check' for i in r['issues'])} to look at. " + head, ""] +
                     [f"- [{i['severity']}] {i['what']}" + (f": \"{i['text']}\"" if i.get("text") else "") for i in r["issues"]])


# ---------------------------------------------------------------- cover letter and LinkedIn checks

CLICHES = ["i am writing to express", "i am writing to apply", "great fit", "perfect fit", "passionate", "dynamic", "leverage",
           "synergy", "i am confident that", "esteemed", "furthermore", "in conclusion", "team player", "hard-working",
           "hardworking", "results-driven", "results driven", "detail-oriented", "self-starter", "go-getter", "think outside the box",
           "seasoned professional", "guru", "ninja", "rockstar", "visionary", "thought leader", "at your earliest convenience",
           "to whom it may concern", "proven track record", "highly motivated", "motivated professional", "wear many hats"]
HEADLINE_MAX, ABOUT_MAX, SEE_MORE = 220, 2600, 250
CTA = re.compile(r"\b(reach out|get in touch|contact me|email me|message me|open to|happy to (talk|chat|connect)|let'?s (talk|connect)|dm me|connect with me)\b", re.I)
WEAK_HOOK = re.compile(r"^\s*(hi|hello|welcome|thanks for (visiting|stopping)|i am a|i'm a|as a)\b", re.I)


def _cliches(text):
    low = text.lower()
    return [c for c in CLICHES if c in low]


def lint_letter(text, company=None, role=None):
    issues = []
    body = re.sub(r"^#.*$", "", text, flags=re.M)
    words = len(re.findall(r"[A-Za-z0-9'’-]+", body))
    paras = [p for p in re.split(r"\n\s*\n", body.strip()) if len(re.findall(r"\w+", p)) >= 15]
    if words > 380:
        issues.append({"kind": "length", "severity": "fix", "what": f"{words} words: cut to 200-320; hiring managers skim"})
    elif words > 320 or words < 170:
        issues.append({"kind": "length", "severity": "check", "what": f"{words} words; aim for 200-320"})
    if not 3 <= len(paras) <= 5:
        issues.append({"kind": "paragraphs", "severity": "check", "what": f"{len(paras)} body paragraphs; four short ones read best"})
    if company and norm(company) not in norm(body):
        issues.append({"kind": "company", "severity": "fix", "what": f"never names {company}: it reads as a form letter"})
    if role and norm(role) not in norm(body):
        issues.append({"kind": "role", "severity": "check", "what": f"doesn't name the role ({role}) by its title"})
    for c in _cliches(body):
        issues.append({"kind": "cliche", "severity": "check", "what": f"cut \"{c}\""})
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", body) if len(x.split()) > 3]
    starts_i = sum(1 for x in sents if re.match(r"^(I|I'm|I’ve|I've|My)\b", x))
    if sents and starts_i / len(sents) > 0.4:
        issues.append({"kind": "i-start", "severity": "check", "what": f"{starts_i} of {len(sents)} sentences start with I or My; lead some with the work or the team"})
    if re.search(r"^\s*[-*•]\s", body, re.M):
        issues.append({"kind": "bullets", "severity": "check", "what": "bullet lists in a letter: write two short stories instead, unless asked"})
    if not re.search(r"\d", body):
        issues.append({"kind": "proof", "severity": "check", "what": "no numbers: name one measurable result from the background"})
    return {"ok": not any(i["severity"] == "fix" for i in issues), "issues": issues, "stats": {"words": words, "paragraphs": len(paras)}}


def li_sections(text):
    """## Headline / ## About / anything else -> dict of section text (lower-case keys)."""
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^#{1,3}\s*(.+?)\s*$", line)
        if m:
            cur = m[1].strip().lower()
            out[cur] = ""
        elif cur:
            out[cur] += line + "\n"
    return {k: v.strip() for k, v in out.items()}


def lint_linkedin(text, terms=None, source_norm=None):
    sec = li_sections(text)
    head, about = sec.get("headline", ""), sec.get("about", sec.get("summary", ""))
    issues = []
    if not head:
        issues.append({"kind": "headline", "severity": "fix", "what": "no ## Headline section"})
    elif len(head) > HEADLINE_MAX:
        issues.append({"kind": "headline", "severity": "fix", "what": f"headline is {len(head)} characters; LinkedIn allows {HEADLINE_MAX}"})
    elif len(head) < 60:
        issues.append({"kind": "headline", "severity": "check", "what": f"headline is only {len(head)} characters: add the specialty and one proof or the tools recruiters search for"})
    if head and re.search(r"\b(seeking|looking for|open to work|unemployed|aspiring)\b", head, re.I):
        issues.append({"kind": "headline", "severity": "check", "what": "lead with what you do, not that you're looking; the Open to Work setting says that"})
    if not about:
        issues.append({"kind": "about", "severity": "fix", "what": "no ## About section"})
    else:
        if len(about) > ABOUT_MAX:
            issues.append({"kind": "about", "severity": "fix", "what": f"About is {len(about)} characters; LinkedIn allows {ABOUT_MAX}"})
        hook = about[:SEE_MORE]
        if WEAK_HOOK.search(about):
            issues.append({"kind": "hook", "severity": "check", "what": "opens with a greeting or 'I am a': the first ~250 characters show before 'see more', so start with what you do and a result",
                           "text": hook[:90]})
        if not re.search(r"\d", hook):
            issues.append({"kind": "hook", "severity": "check", "what": "no number before 'see more': move your best measurable result up"})
        if not CTA.search(about[-400:]):
            issues.append({"kind": "close", "severity": "check", "what": "end with what you're open to and how to reach you"})
        if re.search(r"\b(he|she|they) (is|has|was)\b", about[:200], re.I) or re.match(r"^[A-Z][a-z]+ (is|has)\b", about):
            issues.append({"kind": "voice", "severity": "check", "what": "written in third person; About reads better in first person"})
    for c in _cliches(head + "\n" + about):
        issues.append({"kind": "cliche", "severity": "check", "what": f"cut \"{c}\""})
    kw = None
    if terms:
        both = norm(head + "\n" + about + "\n" + sec.get("skills", ""))
        r = coverage(terms, both, source_norm)
        kw = {"score": r["score"], "missingInBackground": r["missingButInBackground"], "realGaps": r["gaps"],
              "inHeadline": [t["label"] for t in terms if present(t["term"], norm(head))]}
    return {"ok": not any(i["severity"] == "fix" for i in issues), "issues": issues, "keywords": kw,
            "stats": {"headline": len(head), "about": len(about), "aboutWords": len(re.findall(r"\w+", about))}}


def md_checks(r, title):
    st = r["stats"]
    head = f"{title}: " + ("clean. " if not r["issues"] else
                           f"{sum(i['severity'] == 'fix' for i in r['issues'])} to fix, {sum(i['severity'] == 'check' for i in r['issues'])} to look at. ")
    head += ", ".join(f"{k} {v}" for k, v in st.items()) + "."
    out = [head] + [f"- [{i['severity']}] {i['what']}" + (f": \"{i['text']}\"" if i.get("text") else "") for i in r["issues"]]
    k = r.get("keywords")
    if k:
        out += ["", f"Keywords: {k['score']}% of the target terms."
                + (f" In the headline: {', '.join(k['inHeadline'][:6])}." if k["inHeadline"] else " None in the headline.")]
        if k["missingInBackground"]:
            out.append("Missing but in your background (safe to add): " + ", ".join(k["missingInBackground"]))
        if k["realGaps"]:
            out.append("Not in your background (do not add): " + ", ".join(k["realGaps"]))
    return "\n".join(out)


# ---------------------------------------------------------------- gaps across tracked jobs

def job_list(jobs):
    return list(jobs.values()) if isinstance(jobs, dict) and "docs" not in jobs else \
        [d.get("data", d) for d in jobs["docs"]] if isinstance(jobs, dict) else list(jobs)


# ---------------------------------------------------------------- which job first, and what worked

def years_asked(jd):
    """The lowest years figure the post ties to experience, or None."""
    ys = [float(m.group(1)) for line in jd.splitlines() if re.search(r"experience|background|\bin\b", line, re.I)
          and not re.search(r"prefer|nice to have|bonus", line, re.I) for m in YEARS.finditer(line)]
    return min(ys) if ys else None


def rank_jobs(paths, source_norm):
    rows = []
    for p in paths:
        jd = read_any(p)
        r = coverage(extract_terms(jd), source_norm, source_norm)
        total = sum(WEIGHT[t["weight"]] for t in r["terms"])
        backed = sum(WEIGHT[t["weight"]] for t in r["terms"] if t["inBackground"])
        req = [t for t in r["terms"] if t["weight"] == "required"]
        have = sum(t["inBackground"] for t in req)
        share = have / len(req) if req else (backed / total if total else 0)
        call = "strong" if share >= 0.8 else "worth it" if share >= 0.6 else "stretch" if share >= 0.4 else "skip"
        title = next((l.strip().lstrip("# ") for l in jd.splitlines() if l.strip()), Path(p).stem)[:80]
        rows.append({"file": Path(p).name, "title": title, "call": call, "reach": round(100 * backed / total) if total else 0,
                     "required": {"backed": have, "of": len(req)}, "requiredGaps": [t["label"] for t in req if not t["inBackground"]],
                     "yearsAsked": years_asked(jd)})
    order = {"strong": 0, "worth it": 1, "stretch": 2, "skip": 3}
    return sorted(rows, key=lambda r: (order[r["call"]], -r["reach"]))


def md_rank(rows):
    out = ["| # | Job | Call | Reachable match | Required backed | Required gaps | Years asked |", "|---|---|---|---:|---|---|---|"]
    for i, r in enumerate(rows, 1):
        gaps = ", ".join(r["requiredGaps"][:5]) + (" …" if len(r["requiredGaps"]) > 5 else "") or "none"
        out.append(f"| {i} | {r['title'].replace('|', '/')} | {r['call']} | {r['reach']}% | {r['required']['backed']} of {r['required']['of']} | {gaps} | "
                   f"{format(r['yearsAsked'], 'g') + '+' if r['yearsAsked'] else '-'} |")
    return "\n".join(out + ["", "Keywords only. Check years, location, pay and work authorization before choosing."])


def results(jobs):
    """Tracked applications by outcome. A reply is an interview, offer or rejection; still-silent ones count as no reply yet."""
    sent = [j for j in job_list(jobs) if j.get("status") in ("applied", "interview", "offer", "rejected")]
    good = lambda j: j["status"] in ("interview", "offer")
    bands = []
    for label, lo, hi in (("80%+", 80, 101), ("60-79%", 60, 80), ("under 60%", 0, 60)):
        rows = [j for j in sent if isinstance(j.get("scoreAfter"), (int, float)) and lo <= j["scoreAfter"] < hi]
        if rows:
            bands.append({"match": label, "applied": len(rows), "interviews": sum(map(good, rows)), "rejected": sum(j["status"] == "rejected" for j in rows)})
    return {"applied": len(sent), "interviews": sum(map(good, sent)), "rejected": sum(j["status"] == "rejected" for j in sent),
            "noReplyYet": sum(j["status"] == "applied" for j in sent), "byMatch": bands, "enough": len(sent) >= 10}


def md_results(r):
    if not r["applied"]:
        return "No applications marked as sent yet. Set a job's status to applied, interview, offer or rejected."
    out = [f"{r['applied']} applied: {r['interviews']} interviews or offers, {r['rejected']} rejected, {r['noReplyYet']} with no reply yet."]
    if r["byMatch"]:
        out += ["", "| Match after tailoring | Applied | Interviews | Rejected |", "|---|---:|---:|---:|"]
        out += [f"| {b['match']} | {b['applied']} | {b['interviews']} | {b['rejected']} |" for b in r["byMatch"]]
    if not r["enough"]:
        out += ["", "Under 10 applications: too few to draw a conclusion."]
    return "\n".join(out)


# ---------------------------------------------------------------- fit a page, prepare for the interview

def role_blocks(md):
    """[(role heading, index from newest, [bullets])] in the order they appear."""
    out = []
    for line in md.splitlines():
        if re.match(r"^###\s", line):
            out.append((re.sub(r"^#+\s*", "", line).strip(), len(out), []))
        elif re.match(r"^##?\s", line):
            out.append((None, None, []))
        elif out and re.match(r"\s*[-*•]\s+\S", line):
            out[-1][2].append(re.sub(r"^\s*[-*•]\s+", "", line).strip())
    return [b for b in out if b[0]]


def trim(md, terms, words_max):
    """Bullets to cut first when a resume is too long: off-topic, unmeasured and old ones; every role keeps its best."""
    words = lambda s: len(re.findall(r"\w+", s))
    total, rows, cut = words(md), [], []
    for title, age, bl in role_blocks(md):
        for b in bl:
            hits = [t["label"] for t in terms if any(present(n, norm(b)) for n in [t["term"], *IMPLIES.get(t["term"], [])])]
            score = sum(WEIGHT[t["weight"]] for t in terms if t["label"] in hits) + (1.5 if re.search(r"\d", b) else 0) - 0.5 * age
            rows.append({"role": title, "bullet": b, "score": round(score, 1), "terms": hits, "words": words(b)})
    left = {}
    for r in rows:
        left[r["role"]] = left.get(r["role"], 0) + 1
    over = total - words_max
    for r in sorted(rows, key=lambda r: (r["score"], -r["words"])):
        if over <= 0:
            break
        if left[r["role"]] > 1:
            left[r["role"]] -= 1
            over -= r["words"]
            cut.append(r)
    return {"words": total, "target": words_max, "after": total - sum(r["words"] for r in cut), "cut": cut, "fits": over <= 0}


def md_trim(r):
    if not r["cut"]:
        return f"{r['words']} words: already within {r['target']}." if r["fits"] else f"{r['words']} words, over {r['target']}, but every role is down to one bullet: shorten the summary or skills."
    out = [f"{r['words']} words, target {r['target']}. Cut these first ({r['after']} words after):", ""]
    for x in r["cut"]:
        why = ("mentions " + ", ".join(x["terms"][:3])) if x["terms"] else "nothing this job asks for"
        out.append(f"- {x['bullet']}\n  ({x['role'].split('|')[0].strip()}; {why})")
    return "\n".join(out + ([] if r["fits"] else ["", "Still over: every role is down to one bullet. Shorten the summary or skills."]))


def prep(terms, source):
    """Interview prep: the best proof for each thing the job asks for, and the gaps to have an honest answer for."""
    ev = [(b, title.split("|")[1].strip() if title.count("|") else title) for title, _, bl in role_blocks(source) for b in bl]
    ev += [(b, "") for b in bullets(source) if b not in {re.sub(r"\*\*|__", "", x) for x, _ in ev}]
    src_n, rows, gaps = norm(source), [], []
    order = {"required": 0, "mentioned": 1, "preferred": 2}
    for t in sorted(terms, key=lambda t: order[t["weight"]]):
        names = [t["term"]] + [k for k in IMPLIES.get(t["term"], [])]
        hits = [(any(c.isdigit() for c in b), -i, b, w) for i, (b, w) in enumerate(ev) if any(present(n, norm(b)) for n in names)]
        if hits:
            _, _, b, w = max(hits)
            rows.append({"ask": t["label"], "weight": t["weight"], "proof": b, "where": w, "measured": bool(re.search(r"\d", b))})
        elif any(present(n, src_n) for n in names):
            rows.append({"ask": t["label"], "weight": t["weight"], "proof": None, "where": "listed, no story", "measured": False})
        else:
            gaps.append({"ask": t["label"], "weight": t["weight"]})
    return {"proofs": rows, "gaps": gaps}


def md_prep(r):
    out = ["| They ask for | Your proof |", "|---|---|"]
    for x in r["proofs"]:
        out.append(f"| {x['ask']}{' (required)' if x['weight'] == 'required' else ''} | "
                   + (f"{x['proof'].replace('|', '/')}{' (' + x['where'] + ')' if x['where'] else ''}" if x["proof"] else "In your skills list only: have one real example ready") + " |")
    if r["gaps"]:
        out += ["", "Expect a question on: " + ", ".join(g["ask"] + (" (required)" if g["weight"] == "required" else "") for g in r["gaps"])
                + ". Say plainly you haven't used it, then the closest thing you have."]
    return "\n".join(out)


def gap_report(jobs):
    jobs = job_list(jobs)
    count, where = {}, {}
    for j in jobs:
        for g in j.get("gaps") or []:
            k = canon(g)
            count[k] = count.get(k, 0) + 1
            where.setdefault(k, {"label": g, "jobs": []})["jobs"].append(f"{j.get('role', '?')} at {j.get('company', '?')}")
    rows = sorted(({"gap": where[k]["label"], "jobs": n, "of": len(jobs), "where": where[k]["jobs"]} for k, n in count.items()),
                  key=lambda r: (-r["jobs"], r["gap"].lower()))
    return {"jobs": len(jobs), "gaps": rows}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("text"); p.add_argument("file")
    p = sub.add_parser("terms"); p.add_argument("--jd", required=True); p.add_argument("--company"); p.add_argument("--limit", type=int, default=40); p.add_argument("--md", action="store_true")
    p = sub.add_parser("match"); p.add_argument("--jd", required=True); p.add_argument("--resume", required=True)
    p.add_argument("--source", action="append", default=[]); p.add_argument("--terms"); p.add_argument("--company"); p.add_argument("--before", type=int); p.add_argument("--md", action="store_true")
    p = sub.add_parser("verify"); p.add_argument("--source", action="append", required=True); p.add_argument("--check", action="append", required=True)
    p.add_argument("--jd"); p.add_argument("--company"); p.add_argument("--md", action="store_true")
    p = sub.add_parser("diff"); p.add_argument("--source", required=True); p.add_argument("--resume", required=True); p.add_argument("--md", action="store_true")
    p = sub.add_parser("lint"); p.add_argument("file"); p.add_argument("--md", action="store_true")
    p = sub.add_parser("gaps"); p.add_argument("jobs"); p.add_argument("--md", action="store_true")
    p = sub.add_parser("rank"); p.add_argument("jds", nargs="+"); p.add_argument("--source", action="append", required=True); p.add_argument("--md", action="store_true")
    p = sub.add_parser("results"); p.add_argument("jobs"); p.add_argument("--md", action="store_true")
    p = sub.add_parser("trim"); p.add_argument("file"); p.add_argument("--jd"); p.add_argument("--terms"); p.add_argument("--pages", type=float, default=1); p.add_argument("--md", action="store_true")
    p = sub.add_parser("prep"); p.add_argument("--jd", required=True); p.add_argument("--source", action="append", required=True); p.add_argument("--terms"); p.add_argument("--company"); p.add_argument("--md", action="store_true")
    p = sub.add_parser("letter"); p.add_argument("file"); p.add_argument("--company"); p.add_argument("--role"); p.add_argument("--md", action="store_true")
    p = sub.add_parser("linkedin"); p.add_argument("file"); p.add_argument("--jd"); p.add_argument("--terms"); p.add_argument("--company")
    p.add_argument("--source", action="append", default=[]); p.add_argument("--md", action="store_true")
    p = sub.add_parser("docx"); p.add_argument("file"); p.add_argument("-o", "--out", required=True); p.add_argument("--title"); p.add_argument("--font", default="Calibri")
    a = ap.parse_args(argv)

    if a.cmd == "text":
        sys.stdout.write(read_any(a.file))
        return 0
    if a.cmd == "terms":
        t = extract_terms(read_any(a.jd), a.company, a.limit)
        if a.md:
            print("\n".join(("!" if x["weight"] == "required" else "?" if x["weight"] == "preferred" else "") + x["label"] for x in t))
        else:
            print(json.dumps(t, indent=1))
        return 0
    if a.cmd == "match":
        jd = read_any(a.jd)
        terms = read_terms_file(Path(a.terms).read_text()) if a.terms else extract_terms(jd, a.company)
        resume = norm(read_any(a.resume))
        source = norm("\n".join(read_any(s) for s in a.source)) + " " + resume if a.source else None
        r = coverage(terms, resume, source)
        print(md_match(r, a.before) if a.md else json.dumps(r, indent=1))
        return 0
    if a.cmd == "verify":
        checks = []
        for c in a.check:
            text = read_any(c)
            letter = bool(re.search(r"(letter|cover)", Path(c).name, re.I)) or bool(re.search(r"^\s*dear\b", text, re.I | re.M))
            checks.append((Path(c).name, text, letter))
        r = verify([read_any(s) for s in a.source], checks, read_any(a.jd) if a.jd else "", a.company)
        print(md_verify(r) if a.md else json.dumps(r, indent=1))
        return 0 if r["ok"] else 1
    if a.cmd == "lint":
        r = lint(read_any(a.file))
        print(md_lint(r) if a.md else json.dumps(r, indent=1))
        return 0
    if a.cmd == "letter":
        r = lint_letter(read_any(a.file), a.company, a.role)
        print(md_checks(r, "Cover letter check") if a.md else json.dumps(r, indent=1))
        return 0
    if a.cmd == "linkedin":
        terms = read_terms_file(Path(a.terms).read_text()) if a.terms else (extract_terms(read_any(a.jd), a.company) if a.jd else None)
        src = norm("\n".join(read_any(x) for x in a.source)) if a.source else None
        r = lint_linkedin(read_any(a.file), terms, src)
        print(md_checks(r, "LinkedIn check") if a.md else json.dumps(r, indent=1))
        return 0
    if a.cmd == "rank":
        r = rank_jobs(a.jds, norm("\n".join(read_any(s) for s in a.source)))
        print(md_rank(r) if a.md else json.dumps(r, indent=1))
        return 0
    if a.cmd in ("trim", "prep"):
        terms = read_terms_file(Path(a.terms).read_text()) if a.terms else extract_terms(read_any(a.jd), getattr(a, "company", None)) if a.jd else []
        if a.cmd == "trim":
            r = trim(read_any(a.file), terms, round(550 * a.pages))
        else:
            r = prep(terms, "\n".join(read_any(s) for s in a.source))
        print((md_trim if a.cmd == "trim" else md_prep)(r) if a.md else json.dumps(r, indent=1))
        return 0
    if a.cmd == "results":
        r = results(json.loads(Path(a.jobs).read_text()))
        print(md_results(r) if a.md else json.dumps(r, indent=1))
        return 0
    if a.cmd == "gaps":
        r = gap_report(json.loads(Path(a.jobs).read_text()))
        if a.md:
            print("\n".join([f"Gaps across {r['jobs']} tailored jobs:"] +
                            [f"- {g['gap']}: {g['jobs']} of {g['of']} ({'; '.join(g['where'][:3])})" for g in r["gaps"][:10]])
                  if r["gaps"] else "No gaps recorded yet.")
        else:
            print(json.dumps(r, indent=1))
        return 0
    if a.cmd == "diff":
        r = change_log(read_any(a.source), read_any(a.resume))
        print(md_diff(r) if a.md else json.dumps(r, indent=1))
        return 0
    if a.cmd == "docx":
        md = read_any(a.file)
        m = re.search(r"^# (.+)$", md, re.M)
        md_to_docx(md, a.out, a.title or (m.group(1).strip() if m else "Resume"), a.font)
        print(a.out)
        return 0


if __name__ == "__main__":
    sys.exit(main())
