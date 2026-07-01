import re


def clean_text(text: str) -> str:
    text = re.sub(r"<[^>]*?>", "", text)
    text = re.sub(r"http[s]?://\S+", "", text)
    text = re.sub(r"[^a-zA-Z0-9 ]", "", text)
    text = re.sub(r"\s{2,}", " ", text)
    return " ".join(text.split())


def classify_experience_level(title: str, description: str) -> str:
    text = (title + " " + description).lower()
    if any(w in text for w in ["intern", "internship", "co-op", "coop"]):
        return "Intern"
    if any(w in text for w in ["lead", "staff", "principal", "head of", "architect"]):
        return "Lead"
    if any(w in text for w in ["senior", "sr.", " sr ", "5+ year", "7+ year", "8+ year"]):
        return "Senior"
    if any(w in text for w in ["junior", "jr ", "entry level", "entry-level", "associate", "graduate", "fresher", "0-2 year", "0-1 year"]):
        return "Entry"
    return "Mid"


def classify_field_tags(title: str, description: str) -> list[str]:
    text = (title + " " + description).lower()
    tags = []
    if any(w in text for w in ["machine learning", " ml ", "artificial intelligence", "deep learning", "nlp", "large language", "llm", "neural network", "computer vision"]):
        tags.append("AI/ML")
    if any(w in text for w in ["data analyst", "data engineer", "analytics", "tableau", "power bi", "business intelligence", "etl"]):
        tags.append("Data")
    if any(w in text for w in ["react", "vue", "angular", "frontend", "front-end", "ui developer", "next.js", "svelte"]):
        tags.append("Frontend")
    if any(w in text for w in ["node.js", "django", "flask", "fastapi", "spring boot", "backend", "back-end", "express", "rest api", "graphql"]):
        tags.append("Backend")
    if any(w in text for w in ["full stack", "fullstack", "full-stack", "mern", "mean stack"]):
        tags.append("Full Stack")
    if any(w in text for w in ["android", "ios", "flutter", "react native", "mobile developer", "swift", "kotlin"]):
        tags.append("Mobile")
    if any(w in text for w in ["devops", "kubernetes", "docker", "terraform", "cloud engineer", "ci/cd", "site reliability", "sre"]):
        tags.append("DevOps")
    if not tags:
        tags.append("Software Dev")
    return tags
