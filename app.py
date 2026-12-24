"""Local Streamlit dashboard for JobMatch AI."""

import logging

import streamlit as st

from utils.skill_matcher import match_skills

SAMPLE = (
    "Python, SQL, PySpark, AWS, Airflow, Git",
    "We are looking for a Data Engineer with experience in Python, SQL, PySpark, "
    "Amazon Web Services, Apache Airflow, Snowflake, Databricks and Kafka.",
)


def set_inputs(skills="", description=""):
    st.session_state.skills = skills
    st.session_state.description = description


def show_results(result=None):
    """Keep the same dashboard layout before and after analysis."""
    score = result["match_percentage"] if result else None
    if result and score is None:
        st.warning("No technical skills were recognized in the job description. "
                   "Include the section that lists tools, languages, or platforms.")
    elif result and not result["total_user_skills"]:
        st.warning("None of your skills were recognized. Check spelling or try full technology names.")

    with st.container(key="score"):
        label = f"{score:.2f}".rstrip("0").rstrip(".") + "%" if score is not None else "—"
        st.metric("Technical skill match", label)
        if score is not None:
            st.progress(score / 100, text=f"{result['total_matching_skills']} of "
                        f"{result['total_job_skills']} identified skills match")
        elif not result:
            st.caption("Enter your skills and a job description, or load the sample to try it out.")

    cards = [
        ("Identified", "total_job_skills", "work_outline"),
        ("Matching", "total_matching_skills", "check_circle"),
        ("Missing", "total_missing_skills", "add_circle"),
    ]
    for column, (title, key, icon) in zip(st.columns(3), cards):
        column.metric(title, result[key] if result else "—", border=True, icon=f":material/{icon}:")

    if score is None:
        return
    for title, key, color, icon, empty in [
        ("Matching skills", "matching_skills", "green", "check_circle", "No shared skills found."),
        ("Missing skills", "missing_skills", "orange", "add_circle", "You listed every identified skill."),
    ]:
        st.markdown(f":{color}[:material/{icon}:] **{title}**")
        if result[key]:
            with st.container(horizontal=True, gap="xsmall"):
                for name in result[key]:
                    st.badge(name, color=color)
        else:
            st.caption(empty)


st.set_page_config(page_title="JobMatch AI", page_icon=":material/track_changes:", layout="wide")
# Limit styling to the page width, named panels and score. Native widgets keep
# their keyboard controls and Streamlit's mobile stacking behavior.
st.html("""
<style>
.stMainBlockContainer {max-width: 1180px; padding-top: 4.5rem;}
.st-key-inputs, .st-key-analysis {
    background: #101F37; border-radius: 1rem;
}
.st-key-score {
    background: linear-gradient(115deg,#16396C,#122B50);
    border: 1px solid #335F99; border-radius: .85rem;
    padding: 1.15rem 1.3rem;
}
.st-key-score [data-testid="stMetricValue"] {
    font-size: clamp(3rem,5vw,4.3rem); font-weight: 750; line-height: 1.12;
    letter-spacing: -.04em;
}
@media (max-width: 760px) {
    .stMainBlockContainer {padding-inline: 1rem;}
}
/* Keep all three labels readable when the side-by-side panels get narrow. */
@media (max-width: 960px) {
    .st-key-analysis [data-testid="stColumn"] {
        flex: 1 1 100%; min-width: 100%;
    }
}
</style>
""")
st.title(":blue[:material/track_changes:] JobMatch AI", anchor=False)
st.write("Compare your skills with a job description and see which technologies to learn next.")
left, right = st.columns([1, 1.12], gap="medium")
with left, st.container(border=True, key="inputs"):
    st.subheader("Your comparison", anchor=False)
    with st.container(horizontal=True):
        st.button("Load sample", icon=":material/science:", on_click=set_inputs, args=SAMPLE)
        st.button("Clear and reset", icon=":material/restart_alt:", type="tertiary", on_click=set_inputs)
    skills = st.text_input("Your technical skills", key="skills", placeholder="Python, SQL, Power BI")
    st.caption("Separate skills with commas.")
    description = st.text_area("Job description", key="description", height=190,
                               placeholder="Paste the job description, including technical requirements.")
    analyze = st.button("Analyze Match", icon=":material/analytics:", type="primary", width="stretch")

with right, st.container(border=True, key="analysis"):
    st.subheader("Match overview", anchor=False)
    try:
        result = None
        if analyze:
            if not skills.strip():
                st.warning("Enter your technical skills or load the sample to get started.")
            if not description.strip():
                st.warning("Paste a job description so we can identify its technical skills.")
            if skills.strip() and description.strip():
                result = match_skills(skills, description)
        show_results(result)
    except Exception:
        logging.exception("Skill analysis failed")
        st.error("Could not complete the analysis. Try again or check the Streamlit terminal for details.")

st.caption("The score measures technical skill overlap only. It is not an ATS score or a hiring probability.")
