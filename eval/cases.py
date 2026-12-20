from app.schemas import CVData, Education, Project, SkillGroup

EDU = [Education(institution="Example Institute of Technology",
                 degree="B.E. in Computer Engineering", year="2022-2026")]

CASES = {
    "strong": CVData(
        name="Case Strong",
        skills=["Python", "SQL", "FastAPI", "Django", "PostgreSQL", "Redis",
                "Docker", "scikit-learn", "XGBoost", "pandas", "Git"],
        education=EDU,
        projects=[
            Project(
                name="Order Tracker API",
                tech_stack=["FastAPI", "PostgreSQL", "Redis", "Docker"],
                bullets=[
                    "Built a REST API with 12 endpoints and JWT auth, sustaining 500 requests/min in load tests",
                    "Cut p95 latency from 480 ms to 140 ms by adding Redis caching",
                    "Wrote 85 unit tests reaching 91% coverage",
                ],
                link="https://github.com/example/order-tracker",
            ),
            Project(
                name="Churn Predictor",
                tech_stack=["Python", "scikit-learn", "XGBoost", "pandas"],
                bullets=[
                    "Trained XGBoost on 40k customer records, reaching 0.89 ROC-AUC versus a 0.81 logistic baseline",
                    "Deployed the model behind a FastAPI service with a Streamlit dashboard",
                ],
                link="https://github.com/example/churn-predictor",
            ),
            Project(
                name="Log Anomaly Detector",
                tech_stack=["Python", "Isolation Forest", "Docker"],
                bullets=[
                    "Detected anomalies in 2M log lines with 94% precision on a labeled sample",
                    "Containerized the pipeline, cutting setup time from 2 hours to 5 minutes",
                ],
                link="https://github.com/example/log-anomaly",
            ),
        ],
    ),
    "average": CVData(
        name="Case Average",
        skills=["Python", "Django", "SQL", "scikit-learn", "Git", "HTML", "CSS"],
        education=EDU,
        projects=[
            Project(
                name="Student Portal",
                tech_stack=["Django", "SQLite"],
                bullets=["Made a web portal for students", "Added login and a results page"],
            ),
            Project(
                name="House Price Model",
                tech_stack=["Python", "scikit-learn"],
                bullets=["Trained a regression model on a housing dataset",
                         "Compared a few algorithms"],
            ),
        ],
    ),
    "weak": CVData(
        name="Case Weak",
        skills=["Computer", "MS Office", "Internet"],
        education=EDU,
        projects=[Project(name="College project")],
    ),
    "no_projects": CVData(
        name="Case No Projects",
        skills=["Python", "SQL"],
        education=EDU,
        projects=[],
    ),
}

# Mirror production: the parser gives the scorer grouped skills.
SKILL_GROUPS = {
    "strong": {
        "Languages": ["Python", "SQL"],
        "Backend": ["FastAPI", "Django"],
        "Data & ML": ["scikit-learn", "XGBoost", "pandas"],
        "Databases": ["PostgreSQL", "Redis"],
        "Tools": ["Docker", "Git"],
    },
    "average": {
        "Languages": ["Python", "SQL", "HTML", "CSS"],
        "Backend": ["Django"],
        "Data & ML": ["scikit-learn"],
        "Tools": ["Git"],
    },
    "weak": {"Skills": ["Computer", "MS Office", "Internet"]},
    "no_projects": {"Languages": ["Python", "SQL"]},
}

for _name, _cats in SKILL_GROUPS.items():
    CASES[_name].skill_groups = [SkillGroup(category=c, items=i) for c, i in _cats.items()]
