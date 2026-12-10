# Changelog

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
