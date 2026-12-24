"""Local, rule-based skill extraction and comparison."""

import json
import re
from functools import lru_cache
from pathlib import Path

LIBRARY = Path(__file__).resolve().parents[1] / "data" / "skills.json"
SHORT_NAMES = {"adf": "Azure Data Factory", "cdc": "Change Data Capture"}


def normalize(text):
    """Ignore capitalization and repeated whitespace, preserving symbols like + and #."""
    return " ".join(text.casefold().split())


def _unique_fields(pairs):
    # Normally JSON silently keeps only the last occurrence of a repeated key.
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_skills(path=LIBRARY):
    """Validate a categorized JSON file and map each spelling to its display name."""
    data = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
    if not isinstance(data, dict) or not data:
        raise ValueError("Expected a non-empty object of skill categories")

    lookup = {}
    for category, entries in data.items():
        if not category.strip() or not isinstance(entries, list) or not entries:
            raise ValueError(f"Invalid category: {category!r}")
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"name", "aliases"}:
                raise ValueError(f"Expected name and aliases in {category}")
            if not isinstance(entry["aliases"], list):
                raise ValueError(f"Expected an alias list in {category}")
            for term in [entry["name"], *entry["aliases"]]:
                if not isinstance(term, str) or not term.strip():
                    raise ValueError(f"Invalid skill or alias in {category}")
                key = normalize(term)
                if key in lookup or key in SHORT_NAMES:
                    raise ValueError(f"Duplicate or reserved skill spelling: {term}")
                lookup[key] = entry["name"].strip()
    return lookup


@lru_cache(maxsize=1)
def _matcher():
    """Compile the library once. Longer phrases take priority at the same position."""
    lookup = load_skills()
    for short, name in SHORT_NAMES.items():
        lookup[short] = lookup[normalize(name)]
    terms = sorted(lookup, key=len, reverse=True)
    alternatives = "|".join(r"\s+".join(map(re.escape, term.split())) for term in terms)
    pattern = re.compile(r"(?<!\w)(?:" + alternatives + r")(?![\w+#])")
    return lookup, pattern


# Only use nearby evidence in the same sentence for ambiguous job text.
CONTEXT = {
    "adf": r"azure|synapse|adls|databricks|etl|elt|pipelines?|data factory|data integration",
    "cdc": r"change data capture|replication|debezium|kafka|databases?|sql|binlog|etl|data pipelines?|ingestion",
    "spark": r"apache|pyspark|databricks|hadoop|scala|kafka|etl|distributed computing|big data|data processing|clusters?|jobs?|streaming",
    "go": r"golang|backend|back-end|microservices|grpc",
    "r": r"statistics|statistical|tidyverse|rstudio|ggplot2|data analysis",
    "c": r"embedded|firmware|microcontrollers?|pointers|systems programming",
}


def _supported(term, before, after):
    """Check context without interpreting ordinary phrases like 'go to market'."""
    left = re.split(r"[.!?;\n]", before)[-1]
    right = re.split(r"[.!?;\n]", after)[0]
    if term == "go":
        if re.search(r"\b(?:written|developed|programming|microservices|services|code) in $", left):
            return True
        if re.match(r"\s+(to|for|above|beyond|live|the|from|on|ahead|home)\b|-", right):
            return False
    if term in {"r", "c"} and (re.match(r"\s*&\s*d\b|-", right) or left.endswith("&")):
        return False
    if term == "spark" and re.match(r"\s+(innovation|creativity|interest|ideas)\b", right):
        return False
    if re.search(r"\b(?:" + CONTEXT[term] + r")\b", left + " " + right):
        return True
    if term in SHORT_NAMES:
        return False
    # A skill list or a direct programming phrase also provides evidence.
    peer = (r"(?:python|sql|java|javascript|scala|rust|ruby|go|r|c\+\+|c#|c|spark|pyspark|airflow"
            r"|excel|power bi|tableau|aws|azure|gcp|snowflake|dbt)")
    separator = r"(?:\s*[,/|&]\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+)"
    return bool(
        re.search(r"\b(?:skills|languages|tech stack|technologies)\s*:\s*$", left)
        or re.search(r"\b(?:written in|coding in|programming in|proficient in|experience with)\s+$", left)
        or re.match(r"\s+(?:programming|developers?|engineers?|language|experience|skills)\b", right)
        or re.search(r"\b" + peer + separator + "$", left)
        or re.match(separator + peer + r"(?![\w+#])", right)
    )


def extract_skills(text, *, user_input=False):
    """Return distinct canonical names from a description or explicit skill list."""
    if not text or not text.strip():
        return set()
    lookup, pattern = _matcher()
    text = re.sub(r"[^\S\n]+", " ", text.casefold())
    # A user list separates entries by line; job descriptions can wrap a phrase.
    if user_input:
        text = text.replace("\n", ",")
    # Treat a single plus between words as a list separator, preserving C++.
    text = re.sub(r"(?<=\w)\+(?=\w)", ",", text)
    text = re.sub(r"(?<!\w)c\+\+(?:98|03|11|14|17|20|23|26)(?![\w+#])", "c++", text)
    explicit = {part.strip() for part in re.split(r"[,;\n|]", text)} if user_input else set()
    found = set()
    for match in pattern.finditer(text):
        term = normalize(match.group())
        if term in CONTEXT and term not in explicit:
            before = text[max(0, match.start() - 65):match.start()]
            after = text[match.end():match.end() + 65]
            if not _supported(term, before, after):
                continue
        found.add(lookup[term])
    return found


def match_skills(user_skills, job_description):
    """Compare two strings. None means there was no job skill to score."""
    user = extract_skills(user_skills, user_input=True)
    job = extract_skills(job_description)
    matching = job & user
    missing = job - user
    return {
        "match_percentage": round(100 * len(matching) / len(job), 2) if job else None,
        "matching_skills": sorted(matching, key=str.casefold),
        "missing_skills": sorted(missing, key=str.casefold),
        "total_user_skills": len(user),
        "total_job_skills": len(job),
        "total_matching_skills": len(matching),
        "total_missing_skills": len(missing),
    }
