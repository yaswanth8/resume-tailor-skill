# LinkedIn headline and About

Read this before rewriting a LinkedIn profile. Same never-invent rule as the resume: every claim comes from the background.

## Gather

The current headline and About (pasted, or a screenshot), the background (section 1 of SKILL.md), and the target: one job post, the roles the user wants (job-search-profile "Target roles"), or the tracker's most common terms. Don't scrape the profile; ask the user to paste it.

## Headline (220 characters max)

Shape: `<Title they hold or target> | <2-4 core skills recruiters search for> | <one proof or specialty>`.
- `Senior Backend Engineer | Java, Kafka, Kubernetes on AWS | Payment systems processing 4M events a day`
- The title must be one they have held or are qualified for at that level; a target title above their background needs their say-so.
- Lead with what they do, not "Seeking opportunities" or "Aspiring"; the Open to Work setting does that.
- Recruiter search reads the headline heavily: put the exact terms from the target roles here, only those in the background.

## About (2,600 characters max; aim for 900-1,600)

1. **Hook** (the first ~250 characters show before "see more"): what they do and their best result with its number. No "Hi, I'm", no "Welcome to my profile".
2. **Proof** (2-3 short paragraphs): two or three stories, each with the employer, the problem and the result. First person, plain words.
3. **How they work** (1-2 sentences): ownership, mentoring, domains. Only what the background shows.
4. **Close**: what they're open to (role, location or remote, work type) and how to reach them. Work authorization only if the user wants it public.
5. Optional last line: `Skills: ...` with the target terms that are in the background.

## Check and verify (never skip)

1. Write the draft as Markdown with `## Headline` and `## About` (optional `## Skills`) in `linkedin.md`.
2. `python3 scripts/tailor.py linkedin linkedin.md --jd jd.txt --source background.md --md` (or `--terms terms.txt` built from several posts): length limits, the hook, the close, cliches, and the keyword split: present, **missing but in your background** (add them) and **not in your background** (never add).
3. `python3 scripts/tailor.py verify --source background.md --check linkedin.md --md`: every number, title, credential and skill must be backed. Fix every **fix**.

## Deliver

Give the headline and About as two copy-ready blocks with their character counts, then a 3-line "what changed and why", then the keywords left out because they're real gaps. Offer 2 headline alternatives if the user asks. Suggest updating the Skills section with the in-background terms from the check, top 5 first (those can be pinned). Never post or edit the profile for the user.
