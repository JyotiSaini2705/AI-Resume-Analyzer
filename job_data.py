"""
job_data.py
-----------
Static knowledge base mapping each domain to its required skills,
plus helper to build live job-search links (no dataset needed —
always up to date since it queries real job boards).
"""

# Skills every domain should include, regardless of specialization --
# almost every dev/data/security role expects basic version control and
# GitHub usage today.
COMMON_SKILLS = ["git", "github api"]

DOMAIN_SKILLS = {
    "Data Science": [
        "python", "pandas", "numpy", "scikit-learn", "machine learning",
        "sql", "statistics", "data visualization", "matplotlib", "seaborn",
        "deep learning", "tensorflow", "pytorch"
    ],
    "Data Analyst": [
        "sql", "excel", "power bi", "tableau", "python", "pandas",
        "data visualization", "statistics", "data cleaning",
        "google sheets", "dax", "reporting"
    ],
    "Web Development": [
        "html", "css", "javascript", "react", "node.js", "express",
        "mongodb", "sql", "rest api", "typescript", "next.js"
    ],
    "Android Development": [
        "java", "kotlin", "android studio", "xml", "firebase",
        "rest api", "sqlite", "mvvm", "jetpack compose"
    ],
    "AI / Machine Learning": [
        "python", "machine learning", "deep learning", "tensorflow",
        "pytorch", "nlp", "computer vision", "scikit-learn", "keras",
        "opencv", "transformers", "statistics"
    ],
    "Cybersecurity": [
        "networking", "linux", "penetration testing", "owasp",
        "cryptography", "wireshark", "nmap", "python", "sql injection",
        "burp suite", "firewalls", "ethical hacking"
    ],
    "Cloud / DevOps": [
        "aws", "docker", "kubernetes", "linux", "ci/cd", "jenkins",
        "terraform", "azure", "gcp", "ansible", "bash"
    ],
}

# Apply common skills to every domain (dedup, preserve order). Any new
# domain added above automatically gets these too -- no need to repeat
# "git" in each list by hand.
for _domain, _skills in DOMAIN_SKILLS.items():
    for _skill in COMMON_SKILLS:
        if _skill not in _skills:
            _skills.append(_skill)


def get_domain_list():
    return list(DOMAIN_SKILLS.keys())


def get_required_skills(domain):
    return DOMAIN_SKILLS.get(domain, [])


# Domain-specific scoring weights. Rationale: technical-interview-heavy
# domains (Data Science, AI/ML, Web/Android dev) lean on LeetCode-style
# algorithmic screening, so it's weighted normally there. Domains where
# hiring leans more on hands-on/verified credentials than algorithm
# grinding (Cybersecurity, Cloud/DevOps, Data Analyst) shift that weight
# to certifications instead -- a CEH or AWS cert says more about
# real-world readiness in those fields than LeetCode streaks do.
# All rows must sum to 1.0.
DEFAULT_WEIGHTS = {"skills": 0.35, "projects": 0.30, "cgpa": 0.15, "leetcode": 0.20, "certifications": 0.0}
CERT_FOCUSED_WEIGHTS = {"skills": 0.35, "projects": 0.25, "cgpa": 0.15, "leetcode": 0.05, "certifications": 0.20}

DOMAIN_WEIGHTS = {
    "Data Science": DEFAULT_WEIGHTS,
    "Data Analyst": CERT_FOCUSED_WEIGHTS,
    "Web Development": DEFAULT_WEIGHTS,
    "Android Development": DEFAULT_WEIGHTS,
    "AI / Machine Learning": DEFAULT_WEIGHTS,
    "Cybersecurity": CERT_FOCUSED_WEIGHTS,
    "Cloud / DevOps": CERT_FOCUSED_WEIGHTS,
}


def get_domain_weights(domain: str) -> dict:
    return DOMAIN_WEIGHTS.get(domain, DEFAULT_WEIGHTS)


# Keywords used to judge whether a certification is relevant to the
# selected domain, for a small scoring bonus (a CEH cert should count for
# more in Cybersecurity than a generic "Python for Beginners" cert would).
CERT_RELEVANCE_KEYWORDS = {
    "Cybersecurity": ["security", "cyber", "ethical hacking", "penetration",
                       "network", "ceh", "comptia", "soc", "tryhackme",
                       "hack the box", "oscp", "siem"],
    "Cloud / DevOps": ["aws", "azure", "gcp", "cloud", "kubernetes",
                        "docker", "devops", "terraform"],
    "Data Analyst": ["data analysis", "excel", "power bi", "tableau",
                      "sql", "analytics", "data visualization"],
    "Data Science": ["data science", "machine learning", "deep learning",
                      "python", "statistics", "tensorflow", "pytorch"],
    "AI / Machine Learning": ["machine learning", "deep learning", "ai",
                               "tensorflow", "pytorch", "nlp"],
    "Web Development": ["web development", "javascript", "react", "full stack"],
    "Android Development": ["android", "kotlin", "mobile development"],
}


def build_job_search_links(domain, location="India"):
    """
    Generates live job-search URLs for the given domain.
    No static dataset needed -> links are always current.
    """
    query = domain.replace(" / ", " ").replace(" ", "%20")
    loc = location.replace(" ", "%20")
    return {
        "LinkedIn": f"https://www.linkedin.com/jobs/search/?keywords={query}&location={loc}",
        "Naukri": f"https://www.naukri.com/{domain.replace(' / ', '-').replace(' ', '-').lower()}-jobs",
        "Indeed": f"https://www.indeed.com/jobs?q={query}&l={loc}",
    }


def suggest_projects(domain, missing_skills):
    """
    Returns 2-3 beginner-friendly project ideas that would help the
    user cover their missing skills for the chosen domain.
    """
    ideas = {
        "Data Science": [
            "Build an EDA + prediction project on a Kaggle dataset (e.g. house prices) using pandas + scikit-learn.",
            "Create a dashboard (Streamlit/Power BI) visualizing a real dataset.",
        ],
        "Data Analyst": [
            "Clean and analyze a messy real-world dataset (e.g. from Kaggle) in Excel/Python, then build a Power BI or Tableau dashboard from it.",
            "Build an end-to-end sales/marketing analysis project: pull data via SQL, clean it in Python/Excel, and present findings with charts.",
        ],
        "Web Development": [
            "Build a full-stack CRUD app (React + Node.js + MongoDB) — e.g. a task manager or blog.",
            "Clone a well-known UI (e.g. a simplified Netflix/Amazon homepage) with responsive design.",
        ],
        "Android Development": [
            "Build a note-taking or expense-tracker app using Kotlin + Firebase.",
            "Build an app that consumes a public REST API (e.g. weather or movies) with MVVM architecture.",
        ],
        "AI / Machine Learning": [
            "Build an image classifier using CNNs (PyTorch/TensorFlow) on a dataset like CIFAR-10.",
            "Build an NLP project — e.g. sentiment analysis or a chatbot using transformers.",
        ],
        "Cybersecurity": [
            "Set up a home lab and document a penetration test on a deliberately vulnerable app (e.g. DVWA).",
            "Build a simple network scanner or vulnerability checker script in Python.",
        ],
        "Cloud / DevOps": [
            "Containerize an existing app with Docker and deploy it using a CI/CD pipeline (GitHub Actions).",
            "Set up a Kubernetes cluster (minikube) and deploy a multi-container app.",
        ],
    }
    return ideas.get(domain, [])


# Project ideas specifically pitched at "advanced" level (per
# github_analyzer.classify_project_level) -- suggested when none of the
# user's matched GitHub projects reach that tier.
ADVANCED_PROJECT_IDEAS = {
    "Data Science": [
        "Build an end-to-end ML pipeline with experiment tracking (MLflow) and automated retraining, deployed via Docker + CI/CD.",
        "Build a real-time analytics dashboard ingesting streaming data (Kafka) and serving live predictions.",
    ],
    "Data Analyst": [
        "Build an automated ETL + reporting pipeline (SQL + Python) that refreshes a live dashboard on a schedule, with data quality checks.",
        "Build a forecasting model integrated into a BI dashboard, with confidence intervals and scenario analysis.",
    ],
    "Web Development": [
        "Build a full-stack app with real-time features (WebSockets), authentication (OAuth), and a CI/CD deployment pipeline.",
        "Build a scalable microservices-based backend (API gateway + multiple services) with caching (Redis) and containerized deployment.",
    ],
    "Android Development": [
        "Build an app with offline-first architecture (local caching + sync), push notifications, and CI/CD via GitHub Actions/Fastlane.",
        "Build an app integrating real-time features (WebSockets/Firebase real-time DB) with a clean multi-module MVVM architecture.",
    ],
    "AI / Machine Learning": [
        "Fine-tune a transformer/LLM on a custom dataset and deploy it as a production API with monitoring.",
        "Build an MLOps pipeline: automated training, hyperparameter tuning, model versioning, and deployment via Docker/Kubernetes.",
    ],
    "Cybersecurity": [
        "Build a SIEM-style log aggregation and threat-detection pipeline (e.g. ELK stack) with automated alerting.",
        "Conduct and document a full penetration test against a multi-service lab environment, including a written report with remediation steps.",
    ],
    "Cloud / DevOps": [
        "Design and deploy a production-grade Kubernetes setup with auto-scaling, monitoring (Prometheus/Grafana), and a full CI/CD pipeline.",
        "Build infrastructure-as-code (Terraform) for a multi-service, highly-available cloud architecture across multiple environments.",
    ],
}


def suggest_advanced_project(domain: str) -> list:
    """Advanced-tier project ideas for a domain, used to prompt the user
    when their GitHub-verified projects are all beginner/medium level."""
    return ADVANCED_PROJECT_IDEAS.get(domain, [])


# For each skill, the specific tools/libraries to learn and a ready-to-use
# resume phrasing so suggestions are concrete, not just a bare skill name.
SKILL_GUIDANCE = {
    "python": {
        "tools": ["Python 3", "Jupyter Notebook", "VS Code"],
        "resume_line": "Wrote Python scripts to [automate/analyze/build] ...",
    },
    "pandas": {
        "tools": ["pandas", "Jupyter Notebook"],
        "resume_line": "Used Pandas to clean and analyze a dataset of [X] records, handling missing values and outliers.",
    },
    "numpy": {
        "tools": ["NumPy"],
        "resume_line": "Used NumPy for numerical computation and array operations in [project].",
    },
    "scikit-learn": {
        "tools": ["scikit-learn"],
        "resume_line": "Built and evaluated a [classification/regression] model using scikit-learn, achieving X% accuracy.",
    },
    "machine learning": {
        "tools": ["scikit-learn", "XGBoost", "pandas"],
        "resume_line": "Built a machine learning model to predict [outcome], improving accuracy from X% to Y%.",
    },
    "deep learning": {
        "tools": ["PyTorch", "TensorFlow", "Keras"],
        "resume_line": "Built a deep learning model (CNN/RNN) using PyTorch/TensorFlow to [solve X problem], achieving X% accuracy.",
    },
    "tensorflow": {
        "tools": ["TensorFlow", "Keras", "Google Colab"],
        "resume_line": "Trained a neural network in TensorFlow/Keras for [image classification / prediction task].",
    },
    "pytorch": {
        "tools": ["PyTorch", "torchvision", "Google Colab"],
        "resume_line": "Implemented a deep learning model in PyTorch, including data augmentation and transfer learning.",
    },
    "keras": {
        "tools": ["Keras (via TensorFlow)"],
        "resume_line": "Built a CNN using Keras for [image classification task].",
    },
    "nlp": {
        "tools": ["spaCy", "NLTK", "Hugging Face Transformers"],
        "resume_line": "Built an NLP pipeline using spaCy/Transformers for [sentiment analysis / text classification].",
    },
    "computer vision": {
        "tools": ["OpenCV", "PyTorch/torchvision"],
        "resume_line": "Built a computer vision pipeline using OpenCV/PyTorch for [object detection / image processing].",
    },
    "opencv": {
        "tools": ["OpenCV"],
        "resume_line": "Used OpenCV for image preprocessing (cropping, filtering, edge detection) in [project].",
    },
    "transformers": {
        "tools": ["Hugging Face Transformers"],
        "resume_line": "Fine-tuned a pretrained transformer model (e.g. BERT) using Hugging Face for [task].",
    },
    "statistics": {
        "tools": ["scipy.stats", "Excel", "R (optional)"],
        "resume_line": "Applied statistical analysis (hypothesis testing, regression) to validate findings in [project].",
    },
    "sql": {
        "tools": ["MySQL", "PostgreSQL", "SQLite"],
        "resume_line": "Wrote SQL queries (joins, aggregations, subqueries) to extract insights from a database of [X] records.",
    },
    "data visualization": {
        "tools": ["Matplotlib", "Seaborn", "Power BI", "Tableau"],
        "resume_line": "Created visualizations (charts, dashboards) using Matplotlib/Power BI to communicate findings from [dataset].",
    },
    "matplotlib": {
        "tools": ["Matplotlib"],
        "resume_line": "Visualized trends and distributions using Matplotlib in [project/analysis].",
    },
    "seaborn": {
        "tools": ["Seaborn"],
        "resume_line": "Created statistical visualizations (heatmaps, distributions) using Seaborn.",
    },
    "excel": {
        "tools": ["Microsoft Excel (Pivot Tables, VLOOKUP/XLOOKUP, Macros)"],
        "resume_line": "Analyzed [X] records in Excel using pivot tables and formulas to identify [trend/insight].",
    },
    "power bi": {
        "tools": ["Power BI Desktop", "Power Query", "DAX"],
        "resume_line": "Built an interactive Power BI dashboard tracking [X] KPIs for [business area].",
    },
    "tableau": {
        "tools": ["Tableau Public/Desktop"],
        "resume_line": "Built a Tableau dashboard visualizing [X] trends across [Y] dimensions.",
    },
    "data cleaning": {
        "tools": ["pandas", "Excel Power Query", "OpenRefine"],
        "resume_line": "Cleaned and preprocessed a dataset of [X] records, handling missing values, duplicates, and formatting inconsistencies.",
    },
    "google sheets": {
        "tools": ["Google Sheets (formulas, pivot tables, Apps Script)"],
        "resume_line": "Automated a reporting workflow in Google Sheets using formulas and Apps Script.",
    },
    "dax": {
        "tools": ["DAX (Data Analysis Expressions) in Power BI"],
        "resume_line": "Wrote DAX measures in Power BI to calculate [KPI/metric] dynamically.",
    },
    "reporting": {
        "tools": ["Power BI", "Excel", "Google Data Studio / Looker Studio"],
        "resume_line": "Delivered weekly reports on [metric] to stakeholders using Power BI/Excel.",
    },
    "html": {
        "tools": ["HTML5"],
        "resume_line": "Built the structure/markup for [project] using semantic HTML5.",
    },
    "css": {
        "tools": ["CSS3", "Tailwind CSS", "Flexbox/Grid"],
        "resume_line": "Styled a responsive UI for [project] using CSS3/Tailwind, supporting mobile and desktop layouts.",
    },
    "javascript": {
        "tools": ["JavaScript (ES6+)"],
        "resume_line": "Implemented interactive UI features in [project] using JavaScript (ES6+).",
    },
    "typescript": {
        "tools": ["TypeScript"],
        "resume_line": "Migrated/ built [project] in TypeScript for type safety across components.",
    },
    "react": {
        "tools": ["React", "React Router", "Vite/Create React App"],
        "resume_line": "Built a single-page application in React with reusable components and client-side routing.",
    },
    "node.js": {
        "tools": ["Node.js", "Express"],
        "resume_line": "Built a REST API backend using Node.js and Express, handling [X] endpoints.",
    },
    "express": {
        "tools": ["Express.js"],
        "resume_line": "Built REST API routes and middleware using Express.js.",
    },
    "next.js": {
        "tools": ["Next.js"],
        "resume_line": "Built a server-rendered React app using Next.js for improved SEO/performance.",
    },
    "mongodb": {
        "tools": ["MongoDB", "Mongoose"],
        "resume_line": "Designed a MongoDB schema and integrated it with the backend using Mongoose.",
    },
    "rest api": {
        "tools": ["Postman (for testing)", "Express/Flask/FastAPI"],
        "resume_line": "Designed and consumed RESTful APIs to [fetch/send data] between frontend and backend.",
    },
    "java": {
        "tools": ["Java (JDK)", "Android Studio"],
        "resume_line": "Built [feature] in Java following OOP principles.",
    },
    "kotlin": {
        "tools": ["Kotlin", "Android Studio"],
        "resume_line": "Developed Android app features in Kotlin using [Jetpack components].",
    },
    "android studio": {
        "tools": ["Android Studio", "Android SDK"],
        "resume_line": "Built and debugged an Android app in Android Studio, targeting API level [X]+.",
    },
    "xml": {
        "tools": ["Android XML layouts"],
        "resume_line": "Designed responsive Android UI layouts using XML.",
    },
    "firebase": {
        "tools": ["Firebase Auth", "Firestore", "Firebase Cloud Messaging"],
        "resume_line": "Integrated Firebase for authentication and real-time data storage in [app].",
    },
    "sqlite": {
        "tools": ["SQLite", "Room (Android)"],
        "resume_line": "Implemented local data persistence using SQLite/Room database.",
    },
    "mvvm": {
        "tools": ["Android Architecture Components (ViewModel, LiveData)"],
        "resume_line": "Structured the app using MVVM architecture for separation of concerns.",
    },
    "jetpack compose": {
        "tools": ["Jetpack Compose"],
        "resume_line": "Built the UI declaratively using Jetpack Compose.",
    },
    "networking": {
        "tools": ["Wireshark", "Nmap"],
        "resume_line": "Analyzed network traffic using Wireshark to identify [anomaly/protocol behavior].",
    },
    "linux": {
        "tools": ["Ubuntu/Kali Linux", "Bash"],
        "resume_line": "Administered a Linux environment, managing users, permissions, and processes via the command line.",
    },
    "penetration testing": {
        "tools": ["Burp Suite", "Metasploit", "Kali Linux"],
        "resume_line": "Performed a penetration test on [target app/lab] using Burp Suite, identifying [X] vulnerabilities.",
    },
    "owasp": {
        "tools": ["OWASP ZAP", "OWASP Top 10 checklist"],
        "resume_line": "Assessed [application] against the OWASP Top 10, identifying and remediating [vulnerability type].",
    },
    "cryptography": {
        "tools": ["OpenSSL", "Python `hashlib`/`cryptography` library"],
        "resume_line": "Implemented [hashing/encryption] using SHA-256/AES to secure [data].",
    },
    "wireshark": {
        "tools": ["Wireshark"],
        "resume_line": "Captured and analyzed network packets using Wireshark to detect [suspicious activity].",
    },
    "nmap": {
        "tools": ["Nmap"],
        "resume_line": "Performed network reconnaissance and port scanning using Nmap.",
    },
    "sql injection": {
        "tools": ["Burp Suite", "sqlmap", "DVWA (practice lab)"],
        "resume_line": "Identified and demonstrated a SQL injection vulnerability in a test application using sqlmap.",
    },
    "burp suite": {
        "tools": ["Burp Suite Community Edition"],
        "resume_line": "Used Burp Suite to intercept and analyze HTTP traffic for [web app security testing].",
    },
    "firewalls": {
        "tools": ["iptables/ufw", "pfSense (lab)"],
        "resume_line": "Configured firewall rules using iptables/ufw to restrict [traffic type].",
    },
    "ethical hacking": {
        "tools": ["Kali Linux", "TryHackMe/Hack The Box labs"],
        "resume_line": "Completed hands-on ethical hacking labs (TryHackMe/HTB), practicing [reconnaissance/exploitation].",
    },
    "aws": {
        "tools": ["AWS Free Tier (EC2, S3, Lambda)"],
        "resume_line": "Deployed [project] using AWS [S3/EC2/Lambda] for [storage/compute/automation].",
    },
    "docker": {
        "tools": ["Docker", "Docker Compose"],
        "resume_line": "Containerized [application] using Docker for consistent deployment across environments.",
    },
    "kubernetes": {
        "tools": ["Minikube", "kubectl"],
        "resume_line": "Deployed a multi-container application to Kubernetes (Minikube), managing pods and services.",
    },
    "ci/cd": {
        "tools": ["GitHub Actions", "Jenkins"],
        "resume_line": "Set up a CI/CD pipeline using GitHub Actions to automate testing and deployment.",
    },
    "jenkins": {
        "tools": ["Jenkins"],
        "resume_line": "Configured a Jenkins pipeline to automate build and test stages for [project].",
    },
    "terraform": {
        "tools": ["Terraform"],
        "resume_line": "Provisioned cloud infrastructure as code using Terraform.",
    },
    "azure": {
        "tools": ["Azure Free Tier"],
        "resume_line": "Deployed [project] to Azure using [App Service/Functions].",
    },
    "gcp": {
        "tools": ["Google Cloud Free Tier"],
        "resume_line": "Deployed [project] on GCP using [Compute Engine/Cloud Functions].",
    },
    "ansible": {
        "tools": ["Ansible"],
        "resume_line": "Automated server configuration using Ansible playbooks.",
    },
    "bash": {
        "tools": ["Bash scripting"],
        "resume_line": "Wrote Bash scripts to automate [backup/log parsing/deployment] tasks.",
    },
    "git": {
        "tools": ["Git (command line or GUI)"],
        "resume_line": "Used Git for version control, managing branches and pull requests across [project].",
    },
    "github api": {
        "tools": ["GitHub REST API", "PyGithub (Python)"],
        "resume_line": "Used the GitHub API to [fetch repo data / automate a workflow] for [project].",
    },
}


def get_skill_guidance(missing_skills: list) -> list:
    """
    Returns actionable suggestions for each missing skill: specific tools
    to learn and a ready-to-adapt resume bullet, instead of just the bare
    skill name. Falls back to a generic suggestion for any skill not yet
    in the guidance table.
    """
    suggestions = []
    for skill in missing_skills:
        guidance = SKILL_GUIDANCE.get(skill.lower())
        if guidance:
            suggestions.append({
                "skill": skill,
                "tools": guidance["tools"],
                "resume_line": guidance["resume_line"],
            })
        else:
            suggestions.append({
                "skill": skill,
                "tools": [skill],
                "resume_line": f"Used {skill} to [accomplish X] in [project name].",
            })
    return suggestions