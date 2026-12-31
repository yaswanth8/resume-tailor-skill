# Changelog

## 1.4.0 (2026-12-31)
- **One page**: `trim` names the bullets to cut first for a job (off-topic, unmeasured, old) and keeps at least one per role.
- **Interview prep**: `prep` pairs each thing the job asks for with your best proof, and lists the gaps you need an honest answer for.
- **Fixed**: `verify` now catches quiet upgrades of your role: "Led" or "Managed" where your background says "Helped" or "Worked with" must be changed. It passed before.
- Shorter instructions; 4 back-test cases in `tests/test_backtest.py`, 1 new eval.

## 1.3.0 (2026-12-24)
- **Which job first**: `tailor.py rank` compares several postings against your real background: strong, worth it, stretch or skip, with the required gaps for each.
- **What worked**: `tailor.py results` shows interviews by match score from your tracked applications.
- **Fixed**: the skill description was over the 1,024-character limit, which failed the tests on main and could block an upload.
- New tests, 1 new eval; README version line corrected.

## 1.2.0 (2026-12-15)
- **LinkedIn headline and About**: `tailor.py linkedin linkedin.md` checks a `## Headline` / `## About` draft against LinkedIn's limits (220 and 2,600 characters), the hook before "see more", a closing line with what you're open to, and cliches; with `--jd` or `--terms` and `--source` it splits target keywords into present, missing but in your background (safe to add) and real gaps (never add). New `references/linkedin.md` with the headline and About shapes; `verify` runs on the draft like on a resume.
- **Cover letter check**: `tailor.py letter` flags a letter that never names the company, a missing role title, length outside 200-320 words, paragraph count, cliches, too many sentences starting with "I", bullet lists and no measurable result.
- **verify fixes**: "900 ms" is no longer mistaken for an M.S. degree, and section headings like `## About` are skipped.
- 4 new tests, 1 new eval, a sample honest LinkedIn draft in `evals/files/`.

## 1.1.0 (2026-12-10)
- **ATS check**: `tailor.py lint` flags missing standard headings, tables, images, weak openers, long bullets, first person, repeated verbs, mixed date formats and page length. Part of every tailoring run.
- **Application answers and recruiter notes**: short answers to application questions and a LinkedIn or email note, from the same background, checked with `verify`.
- **Gaps across jobs**: `tailor.py gaps` ranks the gaps that repeat across tracked jobs; the dashboard shows the top ones.
- SKILL.md tightened; 3 new tests, 2 new evals.

## 1.0.0 (2026-12-09)
- `/resume-tailor` with a job post and a resume: a tailored resume and cover letter, the keyword match before and after, a plain change log and the real gaps named, not filled.
- Never invents: `scripts/tailor.py verify` flags any number, date, years claim, title word, credential or skill in the output that isn't in your resume, your job-search profile or what you said in the chat.
- Keyword match that knows the difference between "in your background but not on this resume" (PostgreSQL → SQL, Jenkins → CI/CD) and a real gap.
- ATS-friendly Word files (one column, real bullets, no tables) from the tailored Markdown, plus PDF where LibreOffice exists.
- Reads the job-search-profile skill when installed. Tailored Applications dashboard (match lift, gaps, status, copy resume or letter, optional saved master resume), or a paste-back list on plans without artifacts. Once-per-chat update check.
