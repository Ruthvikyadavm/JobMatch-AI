import tempfile
import unittest
from pathlib import Path

from utils.skill_matcher import extract_skills, load_skills, match_skills


class LibraryTests(unittest.TestCase):
    def test_library(self):
        skills = load_skills()
        self.assertEqual(skills["aws"], "Amazon Web Services")
        self.assertEqual(skills["python"], "Python")

    def test_bad_libraries(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.json"
            for content in [
                '{', '[]', '{}', '{"a":[]}', '{"a":1,"a":2}',
                '{"a":[{}]}', '{"a":[{"name":"x","aliases":"abc"}]}',
                '{"a":[{"name":"x","aliases":[" "]}]}',
                '{"a":[{"name":"x","aliases":["X"]}]}',
                '{"a":[{"name":"a","aliases":["X y"]},{"name":"x  Y","aliases":[]}]}',
            ]:
                with self.subTest(content=content), self.assertRaises(ValueError):
                    path.write_text(content, encoding="utf-8")
                    load_skills(path)


class ExtractionTests(unittest.TestCase):
    def test_all_library_spellings(self):
        for spelling, name in load_skills().items():
            with self.subTest(spelling=spelling):
                self.assertEqual(extract_skills(spelling, user_input=True), {name})

    def test_wrapped_phrase(self):
        self.assertEqual(extract_skills("Azure Data\n  Factory"), {"Azure Data Factory"})

    def test_normalization(self):
        self.assertEqual(extract_skills("  pYtHon  3, GcP, google  cloud, Power\tBI"),
                         {"Python", "Google Cloud", "Power BI"})

    def test_substrings(self):
        self.assertEqual(extract_skills("JavaScript MySQL PySpark NoSQL C++ C#"),
                         {"JavaScript", "MySQL", "PySpark", "NoSQL", "C++", "C#"})
        self.assertFalse(extract_skills("JavaBeans MySQLish Pythonista SQLAlchemy"))

    def test_longest(self):
        self.assertEqual(extract_skills("Azure Data Factory, Apache Spark SQL, dbt Cloud, SQL Server"),
                         {"Azure Data Factory", "Spark SQL", "dbt Cloud", "Microsoft SQL Server"})

    def test_separate_mentions(self):
        self.assertEqual(extract_skills("Java/JavaScript, SQL/MySQL, C/C++"),
                         {"Java", "JavaScript", "SQL", "MySQL", "C", "C++"})

    def test_ordinary_prose(self):
        for text in ["Go", "R", "C", "Spark", "Go to market. Spark innovation. R&D. C-suite.",
                     "Go beyond expectations with backend teams.", "CDC guidelines and ADF membership"]:
            with self.subTest(text=text):
                self.assertFalse(extract_skills(text))

    def test_supported_terms(self):
        for text, skill in [("Go developer", "Go"), ("Statistics with R", "R"),
                            ("Embedded C", "C"), ("Spark clusters", "Apache Spark"),
                            ("Python, Spark", "Apache Spark"), ("R and Python", "R")]:
            with self.subTest(text=text):
                self.assertIn(skill, extract_skills(text))

    def test_context_abbreviations(self):
        self.assertEqual(extract_skills("Build ADF pipelines. Implement CDC replication."),
                         {"Azure Data Factory", "Change Data Capture"})
        self.assertFalse(extract_skills("CDC guidelines. ADF members."))
        self.assertNotIn("Change Data Capture", extract_skills("Kafka. Read CDC guidelines."))

    def test_explicit_skills(self):
        self.assertEqual(match_skills("adf, cdc, spark, go, c, r",
                         "Azure Data Factory, Change Data Capture, Apache Spark, Golang, C programming, R language")
                         ["total_matching_skills"], 6)


class ScoreTests(unittest.TestCase):
    def test_scores_and_counts(self):
        self.assertEqual(match_skills("Python, AWS, Git, aws", "AWS, Amazon Web Services, Python, SQL"), {
            "match_percentage": 66.67, "matching_skills": ["Amazon Web Services", "Python"],
            "missing_skills": ["SQL"], "total_user_skills": 3, "total_job_skills": 3,
            "total_matching_skills": 2, "total_missing_skills": 1,
        })

    def test_full(self):
        self.assertEqual(match_skills("Kafka; Airflow\ndbt", "Apache Kafka, Apache Airflow, dbt")
                         ["match_percentage"], 100)

    def test_no_match(self):
        for user in ["", "  ", "Java", None]:
            self.assertEqual(match_skills(user, "SQL")["match_percentage"], 0)

    def test_no_job_skills(self):
        for job in ["", "  ", None, "Excellent communication required"]:
            result = match_skills("Python", job)
            self.assertIsNone(result["match_percentage"])
            self.assertEqual(result["total_job_skills"], 0)
            self.assertEqual(result["missing_skills"], [])
