# Tailoring a resume honestly

The aim: a recruiter skimming for 10 seconds, and an applicant tracking system (ATS) searching for keywords, both find the user's real evidence for this job's must-haves at the top. Nothing is added that the user didn't do.

## The background is the boundary

"Background" = the master resume + the job-search profile (if any) + facts the user stated in this chat. Anything outside it needs the user's yes and a where/when before it goes in.

| Allowed | Not allowed |
|---|---|
| Reorder sections, roles' bullets and skills | Add a tool, language, framework, platform or method that isn't in the background |
| Rewrite the summary for this job | Change a job title, an employer name or a date (not even "Mar" to "Jan") |
| Use the job's word for the same thing ("CI/CD" for a Jenkins pipeline, "SQL" for PostgreSQL queries, "event-driven" for a Kafka pipeline) | Use a general word to imply more ("cloud architecture" for one EC2 deploy) |
| Surface a background fact the master resume left out (from the profile or the chat) | Raise a number, percentage, team size, user count, money figure or years of experience |
| Cut, shorten or merge bullets the job doesn't care about | Upgrade the verb: "helped / contributed / supported" → "led / owned / architected" |
| Group skills so the job's stack comes first | Claim a domain, industry, clearance, certification or degree they don't have |
| Spell out an acronym once ("Infrastructure as Code (Terraform)") so both forms match | Copy sentences from the job description, or add a hidden keyword block (white text, tiny font) |
| Drop an old or irrelevant role to a one-line entry | Remove a role in a way that creates an unexplained gap without telling the user |

Years of experience: use the total the background states. If a profile states per-skill years that are higher than the role dates show, don't put those per-skill figures on the resume; mention it to the user instead. Lower is always safe ("5+ years of Java" from a background that says 8).

When the job's word is not quite true, keep the user's word. "Kafka" is not "event streaming platform design"; "mentored 3 engineers" is not "managed a team of 3".

## Where to spend the words

1. **Summary** (2 to 3 lines, no "I"): the role they are, the years, the two or three must-haves from the job that the background proves best, one standout result with its number. No adjectives that can't be checked ("results-driven", "passionate", "dynamic").
2. **Skills**: one line per group (Languages, Frameworks, Cloud & DevOps, Data, Tools); job's must-haves first in each group; only skills in the background. Remove ones that are both irrelevant to this job and dated.
3. **Most recent role**: 4 to 6 bullets, the job's must-haves first. Older roles: 2 to 4 bullets. Roles older than about 10 years: 1 to 2 bullets or a one-line entry.
4. **Education and certifications**: unchanged, except order (put a certification the job names above the others).

## Bullet formula

Action verb + what they built or changed + the tool or method + the result with its number (only numbers from the background).

- Before: "Worked on the payouts API performance."
- After: "Cut p99 latency of the payouts API from 900 ms to 210 ms by adding Redis caching and rewriting two PostgreSQL queries." (every fact from the master)

If the background has no number for a bullet, don't make one up; write the scope instead ("for 40 enterprise customers", "across 12 services") if that's in the background, or leave it without one.

Vary the opening verbs; don't start three bullets with the same one. One line each where possible, never more than two.

## ATS formatting (what `tailor.py docx` produces)

- One column, no tables, text boxes, headers/footers, icons or photos; contact details in the body.
- Standard headings: Summary, Skills, Experience, Projects, Education, Certifications.
- Role line: Title | Employer, dates on the same line (right tab). Dates as "Mon YYYY – Mon YYYY" or "Present".
- Plain bullets, 10 to 11 pt Calibri (or the user's font), 0.6 to 0.75 inch margins.
- File name: "<Full Name> - <Company> Resume.docx". Send .docx unless the posting asks for PDF.

## Length

- Under ~10 years of experience: one page. 10+ years or senior/staff: two pages. Keep a three-page master only if the user insists; then cut the tailored version to two.
- If it runs over, cut in this order: old roles' bullets, bullets that match nothing in the job, skills the job doesn't use, the summary's second sentence.

## Keyword score: use it, don't chase it

The match score counts which of the job's terms appear. It's a sanity check that the must-haves are visible, not a target. Repeating a term five times, or adding a term the user doesn't have, raises the score and loses the interview. A real gap stays a gap: name it in the reply, and (if it's a must-have) address it honestly in the cover letter.

## Non-tech roles

The same rules work for any field: the "terms" are the job's tools (Salesforce, Excel, Epic, AutoCAD), methods (forecasting, A/B testing, Six Sigma), domains (B2B SaaS, healthcare) and credentials (CPA, PMP, RN license). Credentials and licenses are never added; if the job requires one the user lacks, that goes in the fit check.
