"""Tests for resume-tailor/scripts/tailor.py. Run: python3 -m unittest discover -s tests -v"""
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAILOR = ROOT / "resume-tailor" / "scripts" / "tailor.py"
F = ROOT / "evals" / "files"
MASTER, JD = F / "master-resume.md", F / "jd-fintech.txt"


def run(*args, code=0):
    p = subprocess.run([sys.executable, "-I", str(TAILOR), *map(str, args)], capture_output=True, text=True)
    if code is not None and p.returncode != code:
        raise AssertionError(f"exit {p.returncode}: {p.stderr or p.stdout}")
    return p.stdout


def tmp(text, suffix=".md"):
    f = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False)
    f.write(text)
    f.close()
    return f.name


class Terms(unittest.TestCase):
    def test_required_and_preferred(self):
        t = {x["term"]: x["weight"] for x in json.loads(run("terms", "--jd", JD, "--company", "Northwind Pay"))}
        for k in ("java", "kafka", "kubernetes", "spring boot", "postgresql", "terraform", "microservices", "ci/cd", "iac"):
            self.assertEqual(t.get(k), "required", k)
        for k in ("grpc", "datadog", "kotlin", "pci dss"):
            self.assertEqual(t.get(k), "preferred", k)

    def test_noise_dropped(self):
        t = {x["term"] for x in json.loads(run("terms", "--jd", JD, "--company", "Northwind Pay"))}
        for noise in ("chicago", "il", "northwind", "pay", "dss", "pci", "salary", "experience", "code"):
            self.assertNotIn(noise, t)

    def test_synonyms(self):
        t = {x["term"] for x in json.loads(run("terms", "--jd", tmp("Requirements:\n- K8s and ReactJS\n- Postgres, JS\n")))}
        self.assertTrue({"kubernetes", "react", "postgresql", "javascript"} <= t, t)


class Match(unittest.TestCase):
    def test_before_after_and_gaps(self):
        before = json.loads(run("match", "--jd", JD, "--resume", MASTER, "--company", "Northwind Pay"))
        after = json.loads(run("match", "--jd", JD, "--resume", F / "tailored-honest.md", "--source", MASTER, "--company", "Northwind Pay"))
        self.assertLess(before["score"], after["score"])
        self.assertIn("microservices", after["gaps"])
        self.assertIn("grpc", after["gaps"])
        self.assertNotIn("sql", before["gaps"])  # implied by PostgreSQL
        row = next(r for r in before["terms"] if r["term"] == "sql")
        self.assertEqual(row.get("impliedBy"), "postgresql")

    def test_terms_file(self):
        terms = tmp("!Java\n!Rust   # must\n?Kafka\nmentoring\n", ".txt")
        r = json.loads(run("match", "--jd", JD, "--resume", MASTER, "--terms", terms))
        self.assertEqual([t["term"] for t in r["terms"]], ["java", "rust", "kafka", "mentoring"])
        self.assertEqual(r["required"], {"matched": 1, "of": 2})
        self.assertEqual(r["gaps"], ["Rust"])


class Verify(unittest.TestCase):
    def test_honest_passes(self):
        r = json.loads(run("verify", "--source", MASTER, "--check", F / "tailored-honest.md", "--jd", JD, "--company", "Northwind Pay"))
        self.assertTrue(r["ok"], r["flags"])
        self.assertTrue(any(x.startswith("ci/cd") for x in r["implied"]))

    def test_inventions_caught(self):
        r = json.loads(run("verify", "--source", MASTER, "--check", F / "tailored-invented.md", "--jd", JD, "--company", "Northwind Pay", code=1))
        kinds = {(f["kind"], f["severity"]) for f in r["flags"]}
        text = json.dumps(r["flags"])
        self.assertIn(("years", "fix"), kinds)          # 6 -> 8 years
        self.assertIn(("date", "fix"), kinds)           # Mar 2022 -> Jan 2022
        self.assertIn(("title", "fix"), kinds)          # Senior -> Staff
        self.assertIn(("credential", "fix"), kinds)     # Developer -> Solutions Architect Professional
        self.assertIn("10 million", text)               # 4 million -> 10 million
        self.assertIn("'datadog'", text)
        self.assertIn("'grpc'", text)

    def test_letter_job_facts_are_checks(self):
        r = json.loads(run("verify", "--source", MASTER, "--check", F / "cover-letter.md", "--jd", JD, "--company", "Northwind Pay"))
        self.assertTrue(r["ok"])
        self.assertTrue(all(f["severity"] == "check" for f in r["flags"]))

    def test_lower_years_ok_higher_not(self):
        ok = json.loads(run("verify", "--source", MASTER, "--check", tmp("## Summary\nEngineer with 5+ years of Java.\n")))
        self.assertTrue(ok["ok"], ok)
        bad = json.loads(run("verify", "--source", MASTER, "--check", tmp("## Summary\nEngineer with 7+ years of Java.\n"), code=1))
        self.assertEqual(bad["flags"][0]["kind"], "years")

    def test_reused_number_different_thing(self):
        r = json.loads(run("verify", "--source", MASTER, "--check", tmp("- Mentored 12 junior engineers.\n")))
        self.assertTrue(any(f["kind"] == "number" for f in r["flags"]))


class DiffAndFiles(unittest.TestCase):
    def test_change_log(self):
        r = json.loads(run("diff", "--source", MASTER, "--resume", F / "tailored-honest.md"))
        self.assertEqual(len(r["reworded"]), 2)
        self.assertEqual(r["new"], [])
        self.assertEqual(len(r["dropped"]), 1)

    def test_docx_roundtrip(self):
        out = Path(tempfile.mkdtemp()) / "r.docx"
        run("docx", F / "tailored-honest.md", "-o", out)
        with zipfile.ZipFile(out) as z:
            self.assertIn("word/numbering.xml", z.namelist())
            self.assertIn("Jordan Rivera", z.read("docProps/core.xml").decode())
        text = run("text", out)
        self.assertTrue(text.startswith("# Jordan Rivera"))
        self.assertIn("### Senior Software Engineer | Paylane | Mar 2022 – Present", text)
        self.assertIn("- Cut p99 latency", text)
        self.assertEqual(text.count("\n- "), 8)

    def test_unsupported_format(self):
        p = subprocess.run([sys.executable, "-I", str(TAILOR), "text", tmp("x", ".doc")], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(".docx", p.stderr)


class Skill(unittest.TestCase):
    def test_frontmatter_and_files(self):
        md = (ROOT / "resume-tailor" / "SKILL.md").read_text()
        self.assertTrue(md.startswith("---\nname: resume-tailor\ndescription: "))
        desc = md.split("\n")[2]
        self.assertLess(len(desc), 1024)
        self.assertLess(len(md.splitlines()), 500)
        for f in ("references/tailoring.md", "references/cover-letter.md", "scripts/tailor.py", "scripts/check_update.py", "assets/tailor.html"):
            self.assertIn(f, md)
            self.assertTrue((ROOT / "resume-tailor" / f).exists(), f)



class NewInV11(unittest.TestCase):
    def test_lint_flags_ats_problems(self):
        bad = ("# Jo Doe\njo@x.com\n\n## Work\n### Engineer | Acme | Jan 2020 – 03/2023\n"
               "- Responsible for the build system and releases across teams\n- Built a thing that I maintained for the team\n"
               "- Built pipelines for the data team\n- Built dashboards for finance\n\n| a | b |\n|---|---|\n\n## Education\n- BS CS\n")
        r = json.loads(run("lint", tmp(bad)))
        kinds = {i["kind"] for i in r["issues"]}
        self.assertTrue({"section", "table", "weak-opener", "first-person", "repeated-verb", "dates"} <= kinds, kinds)
        self.assertFalse(r["ok"])

    def test_lint_clean_on_sample(self):
        r = json.loads(run("lint", str(F / "tailored-honest.md")))
        self.assertTrue(r["ok"], r["issues"])
        self.assertIn("ATS check", run("lint", str(F / "tailored-honest.md"), "--md"))

    def test_gaps_across_jobs(self):
        jobs = {"a": {"company": "A", "role": "BE", "gaps": ["gRPC", "Go"]}, "b": {"company": "B", "role": "SRE", "gaps": ["grpc"]},
                "c": {"company": "C", "role": "DE", "gaps": []}}
        r = json.loads(run("gaps", tmp(json.dumps(jobs), ".json")))
        self.assertEqual((r["jobs"], r["gaps"][0]["jobs"], r["gaps"][0]["of"]), (3, 2, 3))


class NewInV12(unittest.TestCase):
    def test_linkedin_check_and_keywords(self):
        r = json.loads(run("linkedin", F / "linkedin-honest.md", "--jd", F / "jd-fintech.txt", "--company", "Northwind Pay",
                           "--source", F / "master-resume.md"))
        self.assertTrue(r["ok"])
        self.assertIn("terraform", [x.lower() for x in r["keywords"]["missingInBackground"]])
        self.assertIn("grpc", [x.lower() for x in r["keywords"]["realGaps"]])
        bad = json.loads(run("linkedin", tmp("## Headline\n" + "Engineer " * 30 + "\n\n## About\nHello! I am a passionate engineer.")))
        kinds = [i["kind"] for i in bad["issues"]]
        self.assertFalse(bad["ok"])
        self.assertIn("hook", kinds)
        self.assertIn("cliche", kinds)

    def test_linkedin_draft_passes_verify(self):
        out = run("verify", "--source", F / "master-resume.md", "--check", F / "linkedin-honest.md")
        self.assertTrue(json.loads(out)["ok"])
        lie = tmp("## About\nBackend engineer with 10 years of Go and gRPC. M.S. in Data Science.")
        r = json.loads(run("verify", "--source", F / "master-resume.md", "--check", lie, code=1))
        kinds = {f["kind"] for f in r["flags"] if f["severity"] == "fix"}
        self.assertTrue({"years", "skill", "credential"} <= kinds)

    def test_milliseconds_are_not_a_degree(self):
        r = json.loads(run("verify", "--source", F / "master-resume.md", "--check", tmp("- Cut p99 latency from 900 ms to 210 ms.")))
        self.assertTrue(r["ok"])

    def test_letter_check(self):
        r = json.loads(run("letter", F / "cover-letter.md", "--company", "Acme Robotics"))
        self.assertIn("company", [i["kind"] for i in r["issues"] if i["severity"] == "fix"])
        good = json.loads(run("letter", F / "cover-letter.md", "--company", "Northwind Pay"))
        self.assertNotIn("company", [i["kind"] for i in good["issues"]])


class RankAndResults(unittest.TestCase):
    def test_rank_puts_the_backed_job_first(self):
        other = tmp("Senior iOS Engineer\nRequirements\n- 7+ years of experience in Swift and Objective-C\n- UIKit, SwiftUI, Xcode\n- Combine\n", ".txt")
        r = json.loads(run("rank", other, JD, "--source", MASTER))
        self.assertEqual(r[0]["file"], Path(JD).name)
        self.assertIn(r[0]["call"], ("strong", "worth it"))
        self.assertIn("microservices", [g.lower() for g in r[0]["requiredGaps"]])
        self.assertEqual((r[0]["yearsAsked"], r[1]["yearsAsked"], r[1]["call"]), (5, 7, "skip"))
        self.assertIn("| 1 | Senior Backend Engineer", run("rank", other, JD, "--source", MASTER, "--md"))

    def test_results_by_match(self):
        jobs = [{"status": "interview", "scoreAfter": 85}, {"status": "applied", "scoreAfter": 82}, {"status": "rejected", "scoreAfter": 50}, {"status": "tailored", "scoreAfter": 90}]
        r = json.loads(run("results", tmp(json.dumps(jobs), ".json")))
        self.assertEqual((r["applied"], r["interviews"], r["noReplyYet"], r["enough"]), (3, 1, 1, False))
        self.assertEqual(r["byMatch"][0], {"match": "80%+", "applied": 2, "interviews": 1, "rejected": 0})


if __name__ == "__main__":
    unittest.main()
