import os
import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    layout="wide",
    page_title="Job Search Platform",
    page_icon="JF",
)


def api(method: str, path: str, **kwargs):
    try:
        with httpx.Client(timeout=60) as client:
            resp = getattr(client, method)(f"{API_URL}{path}", **kwargs)
            resp.raise_for_status()
            return resp.json(), None
    except httpx.HTTPStatusError as e:
        return None, f"API error {e.response.status_code}: {e.response.text}"
    except Exception as e:
        return None, str(e)


# ─── Sidebar navigation ────────────────────────────────────────────────────────
page = st.sidebar.selectbox(
    "Navigation",
    ["Cold Email Generator", "Job Board", "My Applications", "ATS Checker", "Profile & Resume"],
)
st.sidebar.markdown("---")
st.sidebar.caption(f"API: `{API_URL}`")

# ─── Cold Email Generator ──────────────────────────────────────────────────────
if page == "Cold Email Generator":
    st.title("Cold Email Generator")

    profile_data, _ = api("get", "/profile")
    default_name = (profile_data or {}).get("full_name", "") or ""
    default_pitch = (profile_data or {}).get("pitch", "") or ""

    with st.form("email_form"):
        col1, col2 = st.columns([1, 1])
        with col1:
            sender_name = st.text_input("Your Name", value=default_name, placeholder="e.g. Arjun Sharma")
        with col2:
            url_input = st.text_input("Job Posting URL", value="https://jobs.nike.com/job/R-33460")
        sender_pitch = st.text_area(
            "Your Pitch (who you are + what you offer)",
            value=default_pitch,
            placeholder="e.g. I'm a Full Stack Developer with 3 years of experience building scalable web applications...",
            height=80,
        )
        submitted = st.form_submit_button("Generate Cold Emails")

    if submitted:
        if not sender_name or not url_input:
            st.warning("Fill in your name and a URL.")
        else:
            with st.spinner("Scraping page and generating emails..."):
                data, err = api("post", "/generate-email", json={
                    "url": url_input,
                    "sender_name": sender_name,
                    "sender_pitch": sender_pitch,
                })
            if err:
                st.error(err)
            elif data:
                st.success(f"Generated {data['jobs_found']} email(s).")
                for i, email in enumerate(data["emails"], 1):
                    with st.expander(f"Email #{i}", expanded=True):
                        st.code(email, language="markdown")

# ─── Job Board ─────────────────────────────────────────────────────────────────
elif page == "Job Board":
    st.title("Job Board")

    # Controls row
    col1, col2, col3 = st.columns([3, 1, 1])
    with col1:
        search = st.text_input("Search jobs", placeholder="python, react, data scientist...")
    with col2:
        if st.button("Refresh Jobs", use_container_width=True):
            with st.spinner("Fetching from all sources..."):
                result, err = api("post", "/jobs/refresh")
            if err:
                st.error(err)
            else:
                total = result.get("total_inserted", 0)
                st.success(f"Inserted {total} new jobs.")
                for src, info in result.get("sources", {}).items():
                    if "error" in info:
                        st.warning(f"{src}: {info['error']}")
                    else:
                        st.caption(f"{src}: fetched {info['fetched']}, new {info['inserted']}")
    with col3:
        page_num = st.number_input("Page", min_value=1, value=1, step=1)

    # Filter row
    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1:
        recency = st.selectbox("Posted within", ["all", "24h", "48h", "3d", "7d"])
    with fc2:
        exp_level = st.selectbox("Experience", ["All", "Intern", "Entry", "Mid", "Senior", "Lead"])
    with fc3:
        field = st.selectbox("Field", ["All", "Software Dev", "Full Stack", "Frontend", "Backend", "AI/ML", "Data", "Mobile", "DevOps"])
    with fc4:
        remote_only = st.checkbox("Remote only")

    params = {"page": page_num, "limit": 20}
    if search:
        params["search"] = search
    if recency != "all":
        params["posted_within"] = recency
    if exp_level != "All":
        params["experience_level"] = exp_level
    if field != "All":
        params["field_tag"] = field
    if remote_only:
        params["remote"] = "true"

    data, err = api("get", "/jobs", params=params)

    if err:
        st.error(f"Could not load jobs: {err}")
    elif data:
        jobs = data.get("jobs", [])
        total = data.get("total", 0)
        st.caption(f"{total} jobs found")

        if not jobs:
            st.info("No jobs match your filters. Try refreshing or broadening filters.")

        for job in jobs:
            with st.container():
                c1, c2, c3 = st.columns([5, 1, 1])
                with c1:
                    badge = f"`{job['source_platform']}`"
                    remote_badge = " (Remote)" if job.get("remote") else ""
                    exp_badge = f" · {job.get('experience_level', '')}" if job.get("experience_level") else ""
                    tags = " · ".join(job.get("field_tags") or [])
                    posted = job.get("posted_at", "")[:10] if job.get("posted_at") else "?"
                    st.markdown(f"**{job['title']}** — {job['company']}{remote_badge}")
                    st.caption(f"{badge}{exp_badge} · {tags} · {job.get('location') or 'N/A'} · Posted {posted}")
                with c2:
                    st.link_button("Apply", job["apply_url"], use_container_width=True)
                with c3:
                    if st.button("Save", key=f"save_{job['id']}", use_container_width=True):
                        _, err2 = api("post", "/applications", json={"job_id": job["id"], "status": "Saved"})
                        if err2:
                            st.error(err2)
                        else:
                            st.success("Saved!")

                with st.expander("Details / ATS Check / Generate Email"):
                    tabs = st.tabs(["Description", "ATS Check", "Cold Email"])
                    with tabs[0]:
                        desc = job.get("description", "")
                        st.text_area("Job Description", value=desc[:3000], height=200, key=f"desc_{job['id']}", disabled=True)
                    with tabs[1]:
                        res_id = st.number_input("Resume ID", min_value=1, key=f"rid_{job['id']}", value=1)
                        if st.button("Check ATS Score", key=f"ats_{job['id']}"):
                            score_data, serr = api("post", "/profile/resume/ats-score", json={
                                "resume_id": res_id,
                                "job_description": job.get("description", ""),
                            })
                            if serr:
                                st.error(serr)
                            else:
                                st.metric("ATS Score", f"{score_data['score']}/100")
                                col_a, col_b = st.columns(2)
                                with col_a:
                                    st.write("**Matched:**", ", ".join(score_data["matched_keywords"][:15]))
                                with col_b:
                                    st.write("**Missing:**", ", ".join(score_data["missing_keywords"][:15]))
                                if score_data["format_flags"]:
                                    st.warning("Format issues: " + ", ".join(score_data["format_flags"]))
                                st.info(score_data["explanation"])
                    with tabs[2]:
                        profile_data2, _ = api("get", "/profile")
                        em_name = st.text_input("Your Name", value=(profile_data2 or {}).get("full_name", ""), key=f"ename_{job['id']}")
                        em_pitch = st.text_area("Your Pitch", value=(profile_data2 or {}).get("pitch", ""), key=f"epitch_{job['id']}", height=60)
                        job_url = st.text_input("Job URL", value=job["apply_url"], key=f"eurl_{job['id']}")
                        if st.button("Generate Email", key=f"gen_{job['id']}"):
                            em_data, em_err = api("post", "/generate-email", json={
                                "url": job_url,
                                "sender_name": em_name,
                                "sender_pitch": em_pitch,
                            })
                            if em_err:
                                st.error(em_err)
                            else:
                                for email in em_data.get("emails", []):
                                    st.code(email, language="markdown")

                st.divider()

# ─── My Applications ──────────────────────────────────────────────────────────
elif page == "My Applications":
    st.title("My Applications")

    status_filter = st.selectbox("Filter by status", ["All", "Saved", "Applied", "Interviewing", "Rejected", "Offer"])

    params = {}
    if status_filter != "All":
        params["status"] = status_filter

    data, err = api("get", "/applications", params=params)

    if err:
        st.error(err)
    elif data is not None:
        if not data:
            st.info("No applications yet. Save or apply to jobs from the Job Board.")
        for app in data:
            with st.container():
                c1, c2, c3, c4 = st.columns([4, 2, 1, 1])
                with c1:
                    st.markdown(f"**{app.get('job_title', 'N/A')}** — {app.get('company', '')}")
                    st.caption(f"Applied: {str(app.get('applied_at', ''))[:10]}")
                with c2:
                    new_status = st.selectbox(
                        "Status",
                        ["Saved", "Applied", "Interviewing", "Rejected", "Offer"],
                        index=["Saved", "Applied", "Interviewing", "Rejected", "Offer"].index(app["status"]),
                        key=f"status_{app['id']}",
                        label_visibility="collapsed",
                    )
                with c3:
                    if st.button("Update", key=f"upd_{app['id']}", use_container_width=True):
                        _, uerr = api("patch", f"/applications/{app['id']}", json={"status": new_status})
                        if uerr:
                            st.error(uerr)
                        else:
                            st.success("Updated!")
                            st.rerun()
                with c4:
                    if app.get("apply_url"):
                        st.link_button("Apply", app["apply_url"], use_container_width=True)
                notes = st.text_input("Notes", value=app.get("notes") or "", key=f"notes_{app['id']}", label_visibility="collapsed", placeholder="Add notes...")
                if notes != (app.get("notes") or ""):
                    api("patch", f"/applications/{app['id']}", json={"notes": notes})
                st.divider()

# ─── ATS Checker ──────────────────────────────────────────────────────────────
elif page == "ATS Checker":
    st.title("ATS Score Checker")

    col1, col2 = st.columns([1, 1])
    with col1:
        resume_id = st.number_input("Resume ID (upload resume in Profile page first)", min_value=1, value=1)
    with col2:
        st.caption("Upload your resume in the Profile & Resume page to get its ID.")

    jd_text = st.text_area("Paste Job Description", height=300, placeholder="Paste the full job description here...")

    if st.button("Check ATS Score", type="primary"):
        if not jd_text.strip():
            st.warning("Paste a job description first.")
        else:
            with st.spinner("Analyzing..."):
                result, err = api("post", "/profile/resume/ats-score", json={
                    "resume_id": resume_id,
                    "job_description": jd_text,
                })
            if err:
                st.error(err)
            else:
                score = result["score"]
                color = "green" if score >= 70 else ("orange" if score >= 40 else "red")
                st.markdown(f"## Score: <span style='color:{color}'>{score}/100</span>", unsafe_allow_html=True)

                col_a, col_b = st.columns(2)
                with col_a:
                    st.subheader("Matched Keywords")
                    st.write(", ".join(result["matched_keywords"]) or "None")
                with col_b:
                    st.subheader("Missing Keywords")
                    st.write(", ".join(result["missing_keywords"]) or "None")

                if result["format_flags"]:
                    st.warning("Format Issues: " + " | ".join(result["format_flags"]))

                st.info(result["explanation"])

# ─── Profile & Resume ─────────────────────────────────────────────────────────
elif page == "Profile & Resume":
    st.title("Profile & Resume")

    profile_data, perr = api("get", "/profile")
    if perr:
        st.error(f"Could not load profile: {perr}")
        profile_data = {}

    p = profile_data or {}

    tab1, tab2, tab3 = st.tabs(["Profile Info", "Resume Upload", "GitHub Projects"])

    with tab1:
        with st.form("profile_form"):
            st.subheader("Personal Details")
            col1, col2 = st.columns(2)
            with col1:
                full_name = st.text_input("Full Name", value=p.get("full_name") or "")
                email = st.text_input("Email", value=p.get("email") or "")
                phone = st.text_input("Phone", value=p.get("phone") or "")
                address = st.text_input("Address", value=p.get("address") or "")
            with col2:
                work_auth = st.text_input("Work Authorization", value=p.get("work_auth_status") or "", placeholder="e.g. Indian Citizen, OPT, H1-B")
                github_url = st.text_input("GitHub URL", value=p.get("github_url") or "")
                linkedin_url = st.text_input("LinkedIn URL", value=p.get("linkedin_url") or "")
                portfolio_url = st.text_input("Portfolio URL", value=p.get("portfolio_url") or "")

            st.subheader("Cold Email Pitch")
            pitch = st.text_area(
                "Who you are + what you offer (injected into cold emails)",
                value=p.get("pitch") or "",
                height=100,
                placeholder="e.g. I'm a Full Stack Developer with 3 years of experience building scalable web applications using React and Node.js...",
            )

            if st.form_submit_button("Save Profile"):
                _, err = api("put", "/profile", json={
                    "full_name": full_name,
                    "email": email,
                    "phone": phone,
                    "address": address,
                    "work_auth_status": work_auth,
                    "github_url": github_url,
                    "linkedin_url": linkedin_url,
                    "portfolio_url": portfolio_url,
                    "pitch": pitch,
                })
                if err:
                    st.error(err)
                else:
                    st.success("Profile saved!")

    with tab2:
        st.subheader("Upload Resume (PDF)")
        uploaded = st.file_uploader("Choose PDF", type=["pdf"])
        if uploaded and st.button("Upload & Parse"):
            with st.spinner("Parsing resume with AI..."):
                files = {"file": (uploaded.name, uploaded.getvalue(), "application/pdf")}
                try:
                    with httpx.Client(timeout=120) as client:
                        resp = client.post(f"{API_URL}/profile/resume", files=files)
                        resp.raise_for_status()
                        result = resp.json()
                except Exception as e:
                    result = None
                    st.error(str(e))

            if result:
                st.success(f"Resume uploaded! ID: **{result['id']}**  — use this ID in the ATS Checker.")
                parsed = result.get("parsed", {})
                if parsed.get("skills"):
                    st.write("**Skills detected:**", ", ".join(parsed["skills"][:30]))
                if parsed.get("experience"):
                    st.write("**Experience entries:**", len(parsed["experience"]))
                if parsed.get("education"):
                    st.write("**Education entries:**", len(parsed["education"]))

        # List uploaded resumes
        st.divider()
        st.caption("Already uploaded? Enter the resume ID in ATS Checker.")

    with tab3:
        st.subheader("Sync GitHub Projects")
        github_username = st.text_input("GitHub Username", value=(p.get("github_url") or "").replace("https://github.com/", ""))
        linkedin_url_sync = st.text_input("LinkedIn URL (stored for reference)", value=p.get("linkedin_url") or "")

        if st.button("Sync GitHub Projects"):
            with st.spinner("Fetching public repos..."):
                result, err = api("post", "/profile/links", json={
                    "github_username": github_username,
                    "linkedin_url": linkedin_url_sync,
                })
            if err:
                st.error(err)
            else:
                n = result.get("github_projects_synced", 0)
                st.success(f"Synced {n} GitHub projects. These will be used for cold email portfolio matching.")
