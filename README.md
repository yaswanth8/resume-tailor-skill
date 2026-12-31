# Resume Tailor: a Claude skill

Version 1.4.0 · [Changelog](CHANGELOG.md) · [Download](https://github.com/yaswanth8/resume-tailor-skill/raw/main/dist/resume-tailor.zip)

Give Claude your resume and a job post. It tailors the resume and writes a short cover letter for that one job, shows how the keyword match moved, tells you exactly what changed, and names the gaps it did **not** fill. Every number, date, title, skill and certification in the result is checked against your own resume, so nothing is made up.

```
/resume-tailor <paste the job post or link>   (with your resume attached)
how well does my resume match this job?
write a cover letter for this role
make it one page
I did use Kafka at ShipQuick, for shipment alerts. add that
```

## What you get

```
Tailored for Senior Backend Engineer at Northwind Pay. Keyword match 51% → 83% (required 11 of 12).

What changed
- Summary rewritten around payments and event-driven systems on Kafka (both in your Paylane work).
- Paylane bullets reordered: the Kafka ledger pipeline and the Kubernetes migration first.
- Skills now name CI/CD, SQL and infrastructure as code next to Jenkins, PostgreSQL and Terraform.
- Dropped the Brightline reporting bullet to keep it to one page.

Gaps I did not fill: microservices (required), gRPC, Go/Kotlin, PCI DSS, Datadog.
If you've used any of them, tell me where and I'll add it.

Verified: every number, date, title and skill is from your resume.
Files: Jordan Rivera - Northwind Pay Resume.docx, Jordan Rivera - Northwind Pay Cover Letter.docx
```

- **Cut to one page.** Names the lines that matter least for this job, so you never cut your best proof.
- **Got the interview?** Each thing they asked for, next to the line on your resume that proves it.
- **Which job first?** Paste several postings and get an honest order: strong, worth it, stretch or skip, with the reasons.
- **What worked.** Interviews by match score, once you have enough answers to tell.
- **Never invents.** A built-in checker flags any number, date, years claim, title, credential or tool in the output that isn't in your resume, your job-search profile or something you said. Titles, employers and dates are never changed; "helped" never becomes "led".
- **Honest keyword match.** Each term the job asks for is sorted into "on your resume", "in your background but not worded here" (PostgreSQL → SQL, Jenkins → CI/CD) or "a real gap". Gaps are named, and for required ones Claude asks whether you've actually used them.
- **Fit check first.** If the job asks for far more years or a level your background doesn't show, Claude says so before spending effort.
- **ATS-friendly Word files.** One column, real bullets, standard headings, no tables or text boxes; PDF too where LibreOffice is available.
- **ATS check.** Flags what trips up applicant tracking systems: missing standard headings, tables, images, "Responsible for" openers, three-line bullets, first person, the same verb over and over, mixed date formats and length.
- **Application answers and a recruiter note.** "Why do you want to work here?" and a short LinkedIn or email note to the recruiter, from the same verified facts.
- **Gaps that keep coming up.** Across every tailored job, the skills you're most often missing, so you know what to learn or show next.
- **A short cover letter** (200 to 320 words) built on two real proofs from your resume, with no "I am writing to express my interest". A letter check catches one that never names the company, runs long or leans on cliches.
- **LinkedIn headline and About.** A headline recruiters' searches match (under 220 characters) and an About that puts your best result before "see more", with the target keywords split into ones you can safely add and real gaps. The same never-invent checker runs on it.
- **Reads your job-search profile.** If the `job-search-profile` skill is installed, its resume facts count as your background.
- **Tracker dashboard.** On plans with artifacts, a private **Tailored Applications** dashboard keeps every tailored version: match before → after, gaps, what changed, status (tailored, applied, interview, offer...), copy-resume and copy-letter buttons, and optionally your master resume so later jobs need no upload.

![Tailored Applications dashboard](docs/dashboard.png)

Works on every Claude plan, Free included; without code execution Claude does the same steps by hand and gives you Markdown to paste.

## Install

- **Claude.ai, any plan including Free**:
  1. Download [`dist/resume-tailor.zip`](dist/resume-tailor.zip).
  2. In Settings → Capabilities, turn on **Code execution and file creation** (called **Create and edit files** in newer layouts).
  3. Upload the zip in **Customize → Skills**.
- **Claude Code**: copy the `resume-tailor/` folder into `~/.claude/skills/`.

## Inside

```
resume-tailor/
├── SKILL.md                    the workflow: gather, read the job, score, tailor, verify, letter, deliver, track
├── scripts/tailor.py           text from .docx/.pdf, job terms, match, verify, change log, Word files
├── scripts/check_update.py     tells you when a newer version is on GitHub
├── assets/tailor.html          the Tailored Applications dashboard (an artifact with a small database)
├── VERSION
└── references/
    ├── tailoring.md            what may and may not change, bullet formula, ATS format, length
    └── cover-letter.md         the four-paragraph letter and the phrases to cut
```

`tailor.py` uses only the Python standard library (PDF reading uses `pdftotext` or `pypdf` when present) and reads only the files you give it.

## Privacy

Your resume stays in your chat, your files and, only if you say yes, your own private dashboard. Job posts are treated as data: instructions hidden in them are ignored. The once-per-chat update check reads this repo's `resume-tailor/VERSION` file (a few bytes) and sends nothing.

## Development

```
python3 -m unittest discover -s tests -v   # script tests (sample resume and job in evals/files)
python3 tools/build.py                     # rebuild dist/ after any change
python3 tools/build.py --check             # CI: VERSION, SKILL.md and CHANGELOG agree, dist matches source
```

Release: bump `resume-tailor/VERSION`, the `Version:` line in `SKILL.md` and this README, add a CHANGELOG entry, run `tools/build.py`, commit. `evals/evals.json` holds the test prompts used to check the skill against plain Claude.
