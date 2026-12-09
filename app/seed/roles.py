"""Role families and a deterministic generator for the 200-role demo job board."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from app.seed.companies import COMPANIES, CompanySpec
from app.services.skills import normalize_skills

TOTAL_ROLES = 200
SEED = 2026

# level -> (min years, max years or None)
LEVELS: dict[str, tuple[float, float | None]] = {
    "Intern": (0, 1), "Junior": (0, 2), "Mid": (2, 5), "Senior": (5, 9), "Staff": (8, 14), "Principal": (12, None),
}
LEVEL_WEIGHTS = {"Intern": 1.2, "Junior": 2.4, "Mid": 3.0, "Senior": 2.6, "Staff": 1.0, "Principal": 0.7}
PREFIX = {"Junior": "Junior ", "Mid": "", "Senior": "Senior ", "Staff": "Staff ", "Principal": "Principal "}


@dataclass(frozen=True)
class Spec:
    stem: str
    core: tuple[str, ...]
    pool: tuple[str, ...] = ()
    nice: tuple[str, ...] = ()
    langs: tuple[tuple[str, ...], ...] = ()  # pick one bundle
    levels: tuple[str, ...] = ("Junior", "Mid", "Senior", "Staff")
    titles: dict = field(default_factory=dict)  # level -> exact title


@dataclass(frozen=True)
class Family:
    key: str
    category: str
    base_weight: float
    specs: tuple[Spec, ...]
    missions: tuple[str, ...]
    duties: tuple[str, ...]


BACKEND_LANGS = (("Java", "Spring Boot"), ("Go",), ("Python", "FastAPI"), ("Python", "Django"),
                 ("Node.js", "TypeScript"), ("C#", ".NET"))

FAMILIES: tuple[Family, ...] = (
    Family("sde", "Software Engineering", 3.0, (
        Spec("Software Development Engineer", ("Data Structures & Algorithms", "OOP"),
             ("SQL", "REST APIs", "Git", "Linux", "Microservices", "AWS"), ("Docker", "Kafka", "Redis"),
             langs=(("Java",), ("Python",), ("C++",), ("Go",)),
             levels=("Intern", "Junior", "Mid", "Senior", "Staff", "Principal"),
             titles={"Intern": "SDE Intern", "Junior": "SDE I", "Mid": "SDE II", "Senior": "SDE III",
                     "Staff": "Staff Software Engineer", "Principal": "Principal Software Engineer"}),
        Spec("Software Developer", ("Data Structures & Algorithms",),
             ("SQL", "REST APIs", "Git", "Unit Testing", "Agile", "Docker"), ("AWS", "CI/CD"),
             langs=(("Java",), ("Python",), ("C#",), ("JavaScript",)),
             levels=("Junior", "Mid", "Senior")),
    ), ("ship core product features used by millions of customers", "own services end to end from design to on-call"),
        ("design, build and test production services", "review code and raise the bar on engineering quality",
         "work with product managers to break down ambiguous problems", "debug performance issues in production")),
    Family("backend", "Backend", 3.0, (
        Spec("Backend Engineer", ("REST APIs", "SQL"), ("Microservices", "Kafka", "Redis", "Docker", "MongoDB",
             "gRPC", "GraphQL"), ("Kubernetes", "AWS", "Observability"), langs=BACKEND_LANGS,
             levels=("Intern", "Junior", "Mid", "Senior", "Staff")),
        Spec("Java Developer", ("Java", "Spring Boot", "SQL"), ("Microservices", "Kafka", "REST APIs", "Redis"),
             ("Docker", "AWS", "Kubernetes")),
        Spec("Golang Developer", ("Go", "Microservices"), ("gRPC", "Kubernetes", "SQL", "Redis", "Kafka"),
             ("Distributed Systems", "Observability")),
        Spec("Python Backend Developer", ("Python", "REST APIs", "SQL"), ("Django", "FastAPI", "Redis",
             "Docker", "RabbitMQ"), ("AWS", "Kafka")),
    ), ("scale the APIs behind our core product", "build reliable, well-tested backend services"),
        ("design APIs and data models", "build event-driven services on queues and streams",
         "improve latency and reliability of critical paths", "write integration tests and runbooks")),
    Family("frontend", "Frontend", 2.0, (
        Spec("Frontend Engineer", ("JavaScript", "React", "TypeScript"), ("Redux", "Next.js", "HTML", "CSS",
             "Unit Testing", "GraphQL"), ("Playwright", "REST APIs"), levels=("Intern", "Junior", "Mid", "Senior", "Staff")),
        Spec("React Developer", ("React", "JavaScript", "HTML", "CSS"), ("Redux", "TypeScript", "Next.js"),
             ("Unit Testing",)),
        Spec("Angular Developer", ("Angular", "TypeScript"), ("HTML", "CSS", "REST APIs", "Unit Testing"),
             ("React",)),
        Spec("UI Engineer", ("HTML", "CSS", "JavaScript"), ("React", "Vue.js", "TypeScript"), ("Next.js",)),
    ), ("craft fast, accessible interfaces", "own the web experience for our customers"),
        ("build reusable UI components", "improve Core Web Vitals and accessibility",
         "work closely with designers", "write component and end-to-end tests")),
    Family("fullstack", "Full Stack", 2.0, (
        Spec("Full Stack Developer (MERN)", ("MongoDB", "Node.js", "React", "JavaScript"),
             ("TypeScript", "REST APIs", "Redux", "Git"), ("AWS", "Docker")),
        Spec("Full Stack Engineer", ("React", "Node.js", "TypeScript", "SQL"), ("Next.js", "GraphQL", "Docker",
             "REST APIs"), ("AWS", "CI/CD")),
        Spec("Full Stack Developer (Java + React)", ("Java", "Spring Boot", "React"), ("SQL", "REST APIs",
             "TypeScript", "Microservices"), ("Docker", "AWS")),
        Spec("Full Stack Python Developer", ("Python", "Django", "React"), ("SQL", "REST APIs", "JavaScript",
             "Docker"), ("AWS", "Redis")),
    ), ("ship features across the whole stack", "own product areas from database to UI"),
        ("build APIs and the screens that use them", "design database schemas",
         "deploy and monitor what you build", "pair with designers and product managers")),
    Family("mobile", "Mobile", 1.5, (
        Spec("Android Developer", ("Android", "Kotlin"), ("REST APIs", "Git", "Unit Testing", "CI/CD"),
             ("Flutter",)),
        Spec("iOS Developer", ("iOS", "Swift"), ("REST APIs", "Git", "Unit Testing"), ("React Native",)),
        Spec("Flutter Developer", ("Flutter",), ("REST APIs", "Android", "iOS", "Git"), ("Kotlin", "Swift")),
        Spec("React Native Developer", ("React Native", "JavaScript"), ("TypeScript", "Redux", "REST APIs"),
             ("Android", "iOS")),
    ), ("build our mobile apps used by millions", "own app performance and reliability"),
        ("build new app features", "reduce crash rates and app size", "work with backend teams on APIs",
         "ship weekly releases")),
    Family("fde", "Forward Deployed Engineering", 0.6, (
        Spec("Forward Deployed Engineer", ("Python", "SQL", "Stakeholder Management"),
             ("Data Integration", "REST APIs", "AWS", "Docker", "TypeScript"), ("LLMs", "Solution Architecture")),
        Spec("Forward Deployed Engineer, AI", ("Python", "LLMs", "Stakeholder Management"),
             ("RAG", "AI Agents", "Data Integration", "FastAPI"), ("LLM Evaluation", "Prompt Engineering")),
        Spec("Forward Deployed Software Engineer", ("TypeScript", "Python", "Data Integration"),
             ("SQL", "REST APIs", "React", "Stakeholder Management"), ("AWS", "Docker")),
    ), ("deploy our platform inside our largest customers", "turn customer problems into working software"),
        ("embed with customer teams on site", "integrate customer data sources",
         "prototype solutions in days, not months", "feed field learnings back to product")),
    Family("cloud_devops", "Cloud & DevOps", 1.5, (
        Spec("DevOps Engineer", ("CI/CD", "Docker", "Linux"), ("Kubernetes", "Terraform", "AWS", "Ansible",
             "Bash", "Observability"), ("Python", "Go")),
        Spec("Cloud Engineer (AWS)", ("AWS", "Terraform"), ("Kubernetes", "Docker", "Networking", "Serverless",
             "Python"), ("Cloud Security",)),
        Spec("Azure Cloud Engineer", ("Azure", "Terraform"), ("Kubernetes", "Networking", "CI/CD", "C#"),
             ("Cloud Security",)),
        Spec("GCP Cloud Engineer", ("GCP", "Kubernetes"), ("Terraform", "Docker", "Python", "Networking"),
             ("Serverless",)),
        Spec("Platform Engineer", ("Kubernetes", "Terraform", "Go"), ("Docker", "CI/CD", "Observability",
             "Linux"), ("AWS",)),
        Spec("Cloud Architect", ("AWS", "Solution Architecture", "Networking"), ("Kubernetes", "Terraform",
             "Cloud Security", "Serverless"), ("Azure", "GCP"), levels=("Senior", "Staff", "Principal")),
    ), ("build the platform our engineers ship on", "run secure, cost-efficient cloud infrastructure"),
        ("automate infrastructure as code", "build CI/CD pipelines", "harden and right-size cloud accounts",
         "support teams migrating to Kubernetes")),
    Family("sre", "Site Reliability", 1.0, (
        Spec("Site Reliability Engineer", ("Linux", "Observability", "Kubernetes"), ("Go", "Python",
             "Incident Response", "Terraform", "Networking", "Distributed Systems"), ("AWS", "Kafka")),
    ), ("keep our services fast and available", "make on-call boring"),
        ("define SLOs and error budgets", "lead incident response and postmortems",
         "automate toil away", "capacity-plan critical systems")),
    Family("security", "Cybersecurity", 1.0, (
        Spec("SOC Analyst", ("SIEM", "SOC Operations", "Incident Response"), ("Network Security", "Linux",
             "Malware Analysis", "Python"), ("Threat Modeling",), levels=("Intern", "Junior", "Mid", "Senior")),
        Spec("Penetration Tester", ("Penetration Testing", "Burp Suite", "OWASP"), ("Network Security",
             "Python", "Linux", "Application Security"), ("Cloud Security",), levels=("Junior", "Mid", "Senior")),
        Spec("Application Security Engineer", ("Application Security", "OWASP"), ("Threat Modeling",
             "Penetration Testing", "Java", "Python", "CI/CD"), ("Cloud Security",)),
        Spec("Cloud Security Engineer", ("Cloud Security", "AWS", "IAM"), ("Terraform", "Kubernetes",
             "Zero Trust", "Compliance"), ("Incident Response",)),
        Spec("Cybersecurity Engineer", ("Network Security", "Incident Response"), ("SIEM", "Linux", "Python",
             "Zero Trust", "Cryptography"), ("Cloud Security",)),
        Spec("Security Architect", ("Threat Modeling", "Zero Trust", "Cloud Security"), ("IAM", "Compliance",
             "Application Security"), ("Cryptography",), levels=("Senior", "Staff", "Principal")),
        Spec("GRC Analyst", ("Compliance",), ("IAM", "Excel", "Cloud Security"), ("Threat Modeling",),
             levels=("Junior", "Mid", "Senior")),
    ), ("protect our customers and their data", "find and fix weaknesses before attackers do"),
        ("triage alerts and investigate incidents", "test applications and infrastructure for vulnerabilities",
         "build detections and playbooks", "advise engineering teams on secure design")),
    Family("data_eng", "Data Engineering", 1.2, (
        Spec("Data Engineer", ("Python", "SQL", "ETL"), ("Spark", "Airflow", "Kafka", "Snowflake", "dbt", "AWS",
             "Data Warehousing"), ("Docker",)),
        Spec("Big Data Engineer", ("Spark", "Hadoop"), ("Scala", "Python", "Kafka", "SQL"), ("AWS",)),
        Spec("Analytics Engineer", ("SQL", "dbt", "Data Warehousing"), ("Snowflake", "Airflow", "Python"),
             ("BI Tools",)),
    ), ("build the pipelines every team relies on", "make our data trustworthy and fast"),
        ("build batch and streaming pipelines", "model data for analytics",
         "own data quality checks", "optimise warehouse cost and performance")),
    Family("data_sci", "Data Science & Analytics", 1.2, (
        Spec("Data Scientist", ("Python", "Machine Learning", "Statistics"), ("Pandas", "Scikit-learn", "SQL",
             "Deep Learning", "NLP"), ("Spark",)),
        Spec("Data Analyst", ("SQL", "Excel", "BI Tools"), ("Python", "Statistics", "Data Analysis"),
             ("Pandas",), levels=("Intern", "Junior", "Mid", "Senior")),
        Spec("Business Intelligence Analyst", ("SQL", "BI Tools", "Data Warehousing"), ("Excel", "Python"),
             ("dbt",), levels=("Junior", "Mid", "Senior")),
    ), ("turn data into decisions", "measure what matters for the business"),
        ("design experiments and analyse results", "build dashboards for leadership",
         "build predictive models", "present findings to stakeholders")),
    Family("ai_ml", "AI / ML", 1.0, (
        Spec("Machine Learning Engineer", ("Python", "Machine Learning"), ("Deep Learning", "MLOps", "Docker",
             "AWS", "Kubernetes", "Scikit-learn", "Transformers"), ("Spark",),
             langs=(("PyTorch",), ("TensorFlow",)), levels=("Intern", "Junior", "Mid", "Senior", "Staff")),
        Spec("Computer Vision Engineer", ("Computer Vision", "Deep Learning", "PyTorch"), ("Python", "Docker",
             "MLOps"), ("C++",)),
        Spec("NLP Engineer", ("NLP", "Transformers", "Python"), ("PyTorch", "LLMs", "Fine-tuning"), ("MLOps",)),
        Spec("MLOps Engineer", ("MLOps", "Docker", "Kubernetes"), ("AWS", "CI/CD", "Python", "Terraform"),
             ("Observability",)),
        Spec("AI Research Scientist", ("Deep Learning", "PyTorch", "Transformers"), ("Reinforcement Learning",
             "LLMs", "Statistics"), ("Fine-tuning",), levels=("Senior", "Staff", "Principal")),
        Spec("Recommendation Systems Engineer", ("Recommendation Systems", "Machine Learning", "Python"),
             ("Spark", "SQL", "Deep Learning"), ("Kafka",)),
    ), ("put machine learning into production", "build models that power core product features"),
        ("train and evaluate models", "build feature and training pipelines",
         "deploy and monitor models in production", "read papers and turn them into prototypes")),
    Family("agentic", "Agentic AI", 0.8, (
        Spec("Agentic AI Engineer", ("AI Agents", "LangGraph", "Python"), ("RAG", "LangChain", "Vector Databases",
             "LLM Evaluation", "MCP", "FastAPI", "Prompt Engineering"), ("Docker", "AWS")),
        Spec("LLM Engineer", ("LLMs", "RAG", "Python"), ("Fine-tuning", "Vector Databases", "Transformers",
             "LLM Evaluation", "PyTorch"), ("MLOps",)),
        Spec("Generative AI Engineer", ("Generative AI", "LLMs", "Python"), ("Prompt Engineering", "RAG",
             "LangChain", "AWS"), ("Fine-tuning",)),
        Spec("AI Solutions Engineer", ("LLMs", "Stakeholder Management", "Python"), ("RAG", "AI Agents",
             "REST APIs"), ("Solution Architecture",)),
        Spec("Applied AI Engineer (Agents)", ("AI Agents", "MCP", "TypeScript"), ("LangGraph", "LLM Evaluation",
             "Node.js", "RAG"), ("Vector Databases",)),
    ), ("build AI agents that do real work for customers", "take LLM prototypes to reliable production systems"),
        ("design multi-step agent workflows with tools", "build retrieval pipelines over customer data",
         "write evals that catch regressions", "ship guardrails against prompt injection")),
    Family("blockchain", "Blockchain & Web3", 0.15, (
        Spec("Blockchain Developer", ("Blockchain", "Solidity"), ("Ethereum", "Smart Contracts", "Web3",
             "JavaScript", "Rust", "Go"), ("Cryptography",)),
        Spec("Smart Contract Engineer", ("Solidity", "Smart Contracts", "Ethereum"), ("DeFi", "Application Security",
             "Cryptography", "Web3"), ("Rust",)),
        Spec("Bitcoin Protocol Engineer", ("Bitcoin", "C++", "Cryptography"), ("Rust", "Distributed Systems",
             "Networking", "Blockchain"), ("Linux",), levels=("Mid", "Senior", "Staff")),
        Spec("Bitcoin Lightning Developer", ("Bitcoin", "Cryptography"), ("Distributed Systems", "Networking"),
             ("Kotlin",), langs=(("Go",), ("Rust",))),
        Spec("Web3 Full Stack Developer", ("Web3", "React", "Solidity"), ("TypeScript", "Node.js", "Ethereum"),
             ("Smart Contracts",)),
        Spec("Crypto Exchange Backend Engineer", ("Microservices", "Blockchain"), ("Kafka", "Redis", "SQL",
             "Bitcoin"), ("Ethereum",), langs=(("Go",), ("Java",))),
        Spec("DeFi Protocol Engineer", ("DeFi", "Solidity", "Smart Contracts"), ("Ethereum", "Cryptography"),
             ("Rust",)),
    ), ("build secure on-chain infrastructure", "make digital-asset payments safe and simple"),
        ("write and audit smart contracts", "build wallet and node integrations",
         "harden key management and signing flows", "contribute to open-source protocol code")),
    Family("qa", "QA & Test Automation", 1.2, (
        Spec("SDET", ("Test Automation",), ("Selenium", "Playwright", "Cypress", "API Testing", "CI/CD",
             "Unit Testing"), ("Performance Testing",), langs=(("Java",), ("Python",), ("TypeScript",))),
        Spec("QA Automation Engineer", ("Selenium", "Test Automation"), ("Java", "API Testing", "CI/CD", "SQL"),
             ("Playwright",)),
        Spec("Performance Test Engineer", ("Performance Testing",), ("Python", "Observability", "Linux",
             "Java"), ("Kubernetes",), levels=("Mid", "Senior")),
        Spec("QA Engineer (Playwright)", ("Playwright", "TypeScript"), ("API Testing", "CI/CD", "Test Automation"),
             ("Cypress",), levels=("Junior", "Mid", "Senior")),
    ), ("make releases boring and safe", "build test automation the whole team trusts"),
        ("build automated test suites", "test APIs and user flows", "run load tests before big launches",
         "triage and reproduce bugs")),
    Family("eng_mgmt", "Engineering Management", 0.6, (
        Spec("Engineering Manager", ("Team Leadership", "Agile", "System Design"), ("Distributed Systems",
             "Stakeholder Management", "Microservices", "AWS"), ("Solution Architecture",),
             levels=("Senior", "Staff", "Principal"),
             titles={"Senior": "Engineering Manager", "Staff": "Senior Engineering Manager",
                     "Principal": "Director of Engineering"}),
        Spec("Technical Lead", ("Team Leadership", "System Design"), ("Microservices", "Agile", "AWS"),
             ("Distributed Systems",), langs=(("Java",), ("Python",), ("Go",), ("Node.js",)),
             levels=("Senior", "Staff"), titles={"Senior": "Technical Lead", "Staff": "Principal Technical Lead"}),
    ), ("grow a high-performing engineering team", "lead delivery of our most important projects"),
        ("hire and mentor engineers", "run planning and delivery", "make architecture decisions with the team",
         "partner with product and design leadership")),
)

FAMILY_BY_KEY = {f.key: f for f in FAMILIES}
FOCUS_BOOST = 8.0


@dataclass
class RoleSpec:
    company: CompanySpec
    family: Family
    title: str
    level: str
    required_skills: list[str]
    nice_to_have_skills: list[str]
    min_years: float
    max_years: float | None
    location: str
    work_mode: str
    description: str


def _title(spec: Spec, level: str) -> str:
    if level in spec.titles:
        return spec.titles[level]
    if level == "Intern":
        return f"{spec.stem} Intern"
    return f"{PREFIX[level]}{spec.stem}"


def _skills(rng: random.Random, family: Family, spec: Spec, level: str) -> tuple[list[str], list[str]]:
    req = list(spec.core)
    if spec.langs:
        req += list(rng.choice(spec.langs))
    k = 1 if level in ("Intern", "Junior") else 2
    req += rng.sample([s for s in spec.pool if s not in req], min(k, len(spec.pool)))
    order = list(LEVELS)
    if family.key in ("sde", "backend", "fullstack") and order.index(level) >= order.index("Mid"):
        req.append("System Design")
    if family.key in ("sde", "backend") and order.index(level) >= order.index("Senior"):
        req.append("Distributed Systems")
    req = normalize_skills(req)[:7]
    nice = [s for s in spec.nice if s not in req]
    leftover = [s for s in spec.pool if s not in req and s not in nice]
    nice += rng.sample(leftover, min(1, len(leftover)))
    if order.index(level) >= order.index("Staff") and "Team Leadership" not in req:
        nice.append("Team Leadership")
    return req, normalize_skills(nice)[:4]


def _location(rng: random.Random, company: CompanySpec) -> tuple[str, str]:
    if company.headquarters == "Remote":
        return "Remote", "Remote"
    mode = rng.choices(["Onsite", "Hybrid", "Remote"], weights=[0.35, 0.45, 0.2])[0]
    return (f"Remote ({company.headquarters} time zone)" if mode == "Remote" else company.headquarters), mode


def _description(rng: random.Random, company: CompanySpec, family: Family, title: str, level: str,
                 req: list[str], nice: list[str], min_y: float) -> str:
    duties = rng.sample(family.duties, 3)
    intern = " This is a 6-month internship open to final-year students." if level == "Intern" else ""
    years = "Freshers welcome" if min_y == 0 else f"{min_y:g}+ years of experience"
    return (
        f"{company.name} {company.blurb}. We're hiring a {title} to {rng.choice(family.missions)}.{intern}\n\n"
        f"What you'll do:\n" + "\n".join(f"- {d[0].upper() + d[1:]}" for d in duties) + "\n\n"
        f"Required: {', '.join(req)}. {years}.\n"
        f"Nice to have: {', '.join(nice) or 'curiosity'}."
    )


# How many of the 200 roles each family gets, so every category has real coverage.
QUOTAS = {
    "sde": 20, "backend": 20, "frontend": 11, "fullstack": 16, "mobile": 10, "fde": 10, "cloud_devops": 12,
    "sre": 7, "security": 18, "data_eng": 10, "data_sci": 10, "ai_ml": 14, "agentic": 14, "blockchain": 12,
    "qa": 10, "eng_mgmt": 6,
}


def _role_counts(rng: random.Random) -> list[int]:
    """Roles per company: at least 2 each, the rest weighted towards bigger companies."""
    counts = [2] * len(COMPANIES)
    weights = [c.employees ** 0.5 for c in COMPANIES]
    for _ in range(TOTAL_ROLES - sum(counts)):
        counts[rng.choices(range(len(COMPANIES)), weights=weights)[0]] += 1
    return counts


def _assign_families(rng: random.Random, capacity: list[int]) -> list[list[Family]]:
    """Hand each family's quota to companies, strongly preferring companies that focus on it.

    Families hired by the fewest focus companies go first, so niche roles (Bitcoin, FDE...)
    land at the companies that actually hire for them.
    """
    remaining = capacity[:]
    plan: list[list[Family]] = [[] for _ in COMPANIES]
    quota = dict(QUOTAS)
    # Pass 1: every company gets one role from its primary focus (a Web3 firm posts a Web3 role).
    for i, company in enumerate(COMPANIES):
        key = company.focus[0]
        if quota[key] > 0:
            plan[i].append(FAMILY_BY_KEY[key])
            quota[key] -= 1
            remaining[i] -= 1
    # Pass 2: share out the rest, niche families first.
    order = sorted(FAMILIES, key=lambda f: sum(f.key in c.focus for c in COMPANIES))
    for family in order:
        for _ in range(quota[family.key]):
            idx = [i for i, r in enumerate(remaining) if r > 0]
            w = [(FOCUS_BOOST * 4 if family.key in COMPANIES[i].focus else family.base_weight)
                 * remaining[i] / (1 + plan[i].count(family)) for i in idx]
            i = rng.choices(idx, weights=w)[0]
            plan[i].append(family)
            remaining[i] -= 1
    return plan


def generate_roles(seed: int = SEED) -> list[RoleSpec]:
    assert sum(QUOTAS.values()) == TOTAL_ROLES
    rng = random.Random(seed)
    roles: list[RoleSpec] = []
    plan = _assign_families(rng, _role_counts(rng))
    for company, families in zip(COMPANIES, plan):
        taken: set[str] = set()
        for family in families:
            for _attempt in range(50):
                spec = rng.choice(family.specs)
                level = rng.choices(spec.levels, weights=[LEVEL_WEIGHTS[lv] for lv in spec.levels])[0]
                title = _title(spec, level)
                if title not in taken:
                    break
            taken.add(title)
            req, nice = _skills(rng, family, spec, level)
            min_y, max_y = LEVELS[level]
            location, mode = _location(rng, company)
            roles.append(RoleSpec(company, family, title, level, req, nice, min_y, max_y, location, mode,
                                  _description(rng, company, family, title, level, req, nice, min_y)))
    assert len(roles) == TOTAL_ROLES
    return roles