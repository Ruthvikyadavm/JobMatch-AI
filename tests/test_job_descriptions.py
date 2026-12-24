"""Regression checks for realistic prompts and ambiguous skill names."""

import unittest

from utils.skill_matcher import extract_skills, match_skills


class JobDescriptionTests(unittest.TestCase):
    def test_cloud_engineer(self):
        job = ("Build ADF pipelines on Azure. Use SQL and Kafka for CDC replication. "
               "Orchestrate workflows using Apache Airflow.")
        result = match_skills("ADF, SQL, Airflow, CDC", job)
        self.assertEqual(result["missing_skills"], ["Apache Kafka", "Microsoft Azure"])
        self.assertEqual(result["match_percentage"], 66.67)

    def test_analytics_stack(self):
        self.assertEqual(extract_skills("Build reports using Power BI, R, Excel."),
                         {"Power BI", "R", "Microsoft Excel"})

    def test_spark_list(self):
        self.assertEqual(extract_skills("Stack: AWS, Spark, Snowflake"),
                         {"Amazon Web Services", "Apache Spark", "Snowflake"})

    def test_go_context(self):
        self.assertIn("Go", extract_skills("Develop microservices in Go for AWS."))
        self.assertEqual(extract_skills("After training in Python, go home."), {"Python"})
        self.assertFalse(extract_skills("Go for a walk with the backend team."))

    def test_punctuation_and_versions(self):
        self.assertEqual(extract_skills("Python+SQL and C++"), {"Python", "SQL", "C++"})
        self.assertEqual(extract_skills("C++17, C++20, C#/.NET and JavaScript"),
                         {"C++", "C#", ".NET", "JavaScript"})
        self.assertFalse(extract_skills("C++123abc and JavaBeans"))

    def test_analytics_ampersand(self):
        self.assertEqual(extract_skills("R & Python for R&D"), {"R", "Python"})

    def test_developer_stack(self):
        job = "Build REST APIs with Node.js and React.js. Deploy via GitHub Actions."
        self.assertEqual(match_skills("RESTful API, NodeJS, ReactJS, GitHub Actions", job)
                         ["match_percentage"], 100)

    def test_false_positive_overlap(self):
        result = match_skills("Java, SQL, C, Git, Python", "JavaScript, MySQL, C++, GitHub Actions, PySpark")
        self.assertEqual((result["match_percentage"], result["total_missing_skills"]), (0, 5))

    def test_repeated_aliases(self):
        result = match_skills("GCP, google cloud, BigQuery, GCP",
                              "Google Cloud Platform, GCP, Google BigQuery, BigQuery, dbt")
        self.assertEqual(result["total_user_skills"], 2)
        self.assertEqual(result["matching_skills"], ["BigQuery", "Google Cloud"])
        self.assertEqual(result["missing_skills"], ["dbt"])

    def test_no_context(self):
        self.assertFalse(extract_skills("CDC guidelines. ADF members. C-suite and R&D. Spark ideas."))

    def test_long_input(self):
        self.assertEqual(extract_skills("Python, " * 5000 + "SQL"), {"Python", "SQL"})

    def test_line_separated_user_skills(self):
        self.assertEqual(extract_skills("Spark\nSQL", user_input=True), {"Apache Spark", "SQL"})

    def test_duplicate_json_fields(self):
        import json
        from utils.skill_matcher import _unique_fields
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            json.loads('{"name":"Python","name":"SQL"}', object_pairs_hook=_unique_fields)
