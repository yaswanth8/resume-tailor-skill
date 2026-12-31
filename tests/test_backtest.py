"""Back-test: everyday cases the 1.3.0 release got wrong, plus the commands added in 1.4.0."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILL_ROOT") or Path(__file__).resolve().parent.parent)
SCRIPTS = ROOT / "resume-tailor" / "scripts"


def run(script, *args, stdin=None, **files):
    """Run a script in a fresh folder holding `files` (name__ext=content); return its text."""
    with tempfile.TemporaryDirectory() as d:
        for name, content in files.items():
            text = content if isinstance(content, str) else json.dumps(content)
            (Path(d) / name.replace("__", ".")).write_text(text)
        r = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], cwd=d, input=stdin,
                           capture_output=True, text=True)
        out = r.stdout + "".join(p.read_text() for p in Path(d).glob("*.ics"))
        return out if r.returncode in (0, 1) and out else out + r.stderr


def data(*args, **kw):
    return json.loads(run(*args, **kw))


BG = """# Jordan Rivera
jordan@example.com | Chicago
## Experience
### Software Engineer | Paylane | Mar 2021 - Present
- Helped migrate 40 services to Kubernetes, cutting deploy time 60%
- Built a Kafka ledger pipeline handling 2M events a day
- Wrote onboarding docs for new hires
### Junior Developer | Acme | Jun 2018 - Feb 2021
- Built internal HR forms in PHP
- Maintained Jenkins jobs
## Skills
Java, Kafka, PostgreSQL, Kubernetes, Jenkins
"""
JD = """Senior Backend Engineer
Requirements:
- Java and Kafka
- Kubernetes in production
- Experience with gRPC
"""


class Fixes(unittest.TestCase):
    def test_helped_must_not_become_led(self):
        out = run("tailor.py", "verify", "--source", "bg.md", "--check", "t.md", "--md", bg__md=BG,
                  t__md=BG.replace("Helped migrate", "Led the migration of"))
        self.assertRegex(out, r"\[fix\].*(?i:led)")
        self.assertIn("60%", out)

    def test_an_honest_resume_still_passes(self):
        out = run("tailor.py", "verify", "--source", "bg.md", "--check", "t.md", "--md", bg__md=BG, t__md=BG)
        self.assertNotIn("[fix]", out)
        self.assertNotIn("Traceback", out)


class Features(unittest.TestCase):
    def test_trim_cuts_the_off_topic_line_not_the_proof(self):
        r = run("tailor.py", "trim", "r.md", "--jd", "jd.txt", "--pages", "0.1", "--md", r__md=BG, jd__txt=JD)
        self.assertIn("HR forms", r)

    def test_prep_pairs_asks_with_proof_and_names_gaps(self):
        r = run("tailor.py", "prep", "--jd", "jd.txt", "--source", "bg.md", "--md", bg__md=BG, jd__txt=JD)
        self.assertIn("ledger pipeline", r)
        self.assertRegex(r, r"(?i)grpc")


if __name__ == "__main__":
    unittest.main()
