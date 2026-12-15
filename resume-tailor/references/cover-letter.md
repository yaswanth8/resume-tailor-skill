# Cover letter

A short letter that a hiring manager actually reads, written for this one job (never a reused letter with the name swapped): why this job, two proofs, honesty about the gap, done. 200 to 320 words, plain text with paragraphs, no bullet lists unless the user asks.

## Shape

```
# <Full Name>
<City, ST · email · phone · LinkedIn>   (same contact line as the resume)

<Month D, YYYY>

Dear <Hiring manager's name if the post names one, else "<Company> hiring team">,

1. Hook (2 to 3 sentences): the role by its exact title, and the specific problem or product from the job post that the user's background fits. Facts about the company come only from the job post or a page the user gave; never invent a product launch, funding round or value.

2. Proof (3 to 4 sentences): the best evidence for the job's top must-have, with its number, from the background. Name the employer.

3. Second proof (2 to 3 sentences): another must-have, or the way they work (on-call ownership, mentoring), again with a real example.

4. Gap and close (2 to 3 sentences): if a required item is a real gap, one honest line ("I haven't used gRPC in production; I've built REST and Kafka interfaces and would pick it up quickly"), only if it helps. Then a plain close: they'd like to talk about <the problem>. No begging, no "I look forward to hearing from you at your earliest convenience".

Best regards,
<Full Name>
```

## Rules

- Same never-invent rule as the resume: every claim about the user must be in the background. Run `tailor.py verify` on the letter, then `tailor.py letter cover-letter.md --company "<Company>" --role "<Role>" --md` for length, paragraphs, the company and role named, cliches, too many sentences starting with "I", and a missing number. Fix every **fix**.
- Don't repeat the resume line by line; pick two stories and tell them in one or two sentences each.
- Mirror the job's language for the problems ("reliability of payments", "high-throughput services"), not its boilerplate.
- Cut: "I am writing to express my interest", "I believe I would be a great fit", "passionate", "dynamic", "leverage", "synergy", "I am confident that", "esteemed organization", "Furthermore", "In conclusion".
- Work authorization or sponsorship: don't mention it unless the user asks or the post asks for it in the letter.
- If the user wants no letter, or the application has no place for one, skip it; a short "note to recruiter" (3 to 4 sentences, same rules) is the alternative for LinkedIn messages.
