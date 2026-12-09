"""Skill normalisation and explainable matching.

A small alias taxonomy maps synonyms ("sklearn", "scikit learn") onto a
canonical skill so matching is not fooled by spelling, and related skills
(e.g. "Image Processing" ~ "Computer Vision") earn partial credit.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# canonical -> aliases (lower-case)
SKILL_ALIASES: dict[str, list[str]] = {
    "Python": ["python", "python3"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js", "ecmascript"],
    "TypeScript": ["typescript", "ts"],
    "C++": ["c++", "cpp"],
    "Go": ["golang"],
    "SQL": ["sql", "mysql", "postgresql", "postgres", "sqlite"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3", "tailwind", "sass"],
    "React": ["react", "react.js", "reactjs"],
    "Node.js": ["node.js", "nodejs", "express.js"],
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "Flask": ["flask"],
    "Docker": ["docker", "containers", "containerization"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services", "ec2", "s3", "sagemaker"],
    "GCP": ["gcp", "google cloud", "vertex ai"],
    "Azure": ["azure"],
    "Git": ["git", "github", "gitlab"],
    "CI/CD": ["ci/cd", "github actions", "jenkins", "continuous integration"],
    "Machine Learning": ["machine learning", "ml", "predictive modeling", "predictive models"],
    "Deep Learning": ["deep learning", "neural networks", "neural network", "dl"],
    "PyTorch": ["pytorch", "torch"],
    "TensorFlow": ["tensorflow", "tf", "keras"],
    "Scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "NLP": ["nlp", "natural language processing", "text mining"],
    "Computer Vision": ["computer vision", "cv", "opencv", "image processing", "image recognition"],
    "LLMs": ["llm", "llms", "large language models", "gpt", "openai api", "gemini api", "claude api", "llm apis"],
    "Transformers": ["transformers", "transformer models", "transformer", "bert", "hugging face", "huggingface"],
    "MLOps": ["mlops", "mlflow", "model deployment", "kubeflow"],
    "Data Analysis": ["data analysis", "data analytics", "eda", "exploratory data analysis"],
    "Statistics": ["statistics", "statistical modeling", "probability", "a/b testing"],
    "Spark": ["spark", "pyspark", "apache spark"],
    "REST APIs": ["rest api", "rest apis", "restful"],
    # --- languages -----------------------------------------------------------
    "C#": ["c#", "csharp"],
    ".NET": [".net", "dotnet", "asp.net", ".net core"],
    "Rust": ["rust"],
    "Kotlin": ["kotlin"],
    "Swift": ["swift", "swiftui"],
    "Scala": ["scala"],
    "Bash": ["bash", "shell scripting"],
    # --- software engineering fundamentals --------------------------------------
    "Data Structures & Algorithms": ["data structures & algorithms", "data structures and algorithms", "dsa",
                                     "data structures", "algorithms", "competitive programming", "leetcode"],
    "OOP": ["oop", "object-oriented programming", "object oriented programming", "object-oriented design"],
    "System Design": ["system design", "high-level design", "low-level design", "hld", "lld"],
    "Distributed Systems": ["distributed systems", "distributed computing"],
    "Microservices": ["microservices", "micro-services", "microservice architecture"],
    "Linux": ["linux", "unix", "ubuntu"],
    # --- backend -----------------------------------------------------------------
    "Spring Boot": ["spring boot", "spring framework", "hibernate"],
    "GraphQL": ["graphql"],
    "gRPC": ["grpc", "protobuf"],
    "Kafka": ["kafka", "apache kafka"],
    "RabbitMQ": ["rabbitmq"],
    "Redis": ["redis"],
    "MongoDB": ["mongodb", "mongo"],
    "Elasticsearch": ["elasticsearch", "opensearch", "elk"],
    # --- frontend & mobile -------------------------------------------------------
    "Next.js": ["next.js", "nextjs"],
    "Angular": ["angular", "angularjs"],
    "Vue.js": ["vue", "vue.js", "vuejs"],
    "Redux": ["redux", "redux toolkit"],
    "Android": ["android", "android sdk", "jetpack compose"],
    "iOS": ["ios", "uikit"],
    "Flutter": ["flutter", "dart"],
    "React Native": ["react native"],
    # --- cloud, devops, sre --------------------------------------------------------
    "Terraform": ["terraform", "infrastructure as code", "iac", "pulumi"],
    "Ansible": ["ansible", "chef", "puppet"],
    "Observability": ["observability", "prometheus", "grafana", "datadog", "opentelemetry", "new relic", "monitoring"],
    "Serverless": ["serverless", "aws lambda", "lambda functions", "cloud functions"],
    "Networking": ["networking", "tcp/ip", "dns", "load balancing", "vpc"],
    # --- security ----------------------------------------------------------------
    "Penetration Testing": ["penetration testing", "pentesting", "pentest", "vapt", "ethical hacking", "red teaming"],
    "Burp Suite": ["burp suite", "burp", "metasploit", "nmap"],
    "OWASP": ["owasp", "owasp top 10"],
    "Application Security": ["application security", "appsec", "sast", "dast", "secure code review"],
    "SIEM": ["siem", "splunk", "qradar", "microsoft sentinel", "elastic siem"],
    "SOC Operations": ["soc operations", "security operations center", "security operations", "soc analyst",
                       "alert triage"],
    "Incident Response": ["incident response", "dfir", "threat hunting", "digital forensics"],
    "Network Security": ["network security", "firewalls", "firewall", "ids/ips", "intrusion detection"],
    "Cloud Security": ["cloud security", "cspm", "cloud security posture"],
    "IAM": ["iam", "identity and access management", "okta", "active directory"],
    "Zero Trust": ["zero trust"],
    "Threat Modeling": ["threat modeling", "threat modelling", "stride"],
    "Cryptography": ["cryptography", "encryption", "pki", "elliptic curve"],
    "Compliance": ["compliance", "iso 27001", "soc 2", "gdpr", "pci dss", "grc", "risk assessment"],
    "Malware Analysis": ["malware analysis", "reverse engineering"],
    # --- data ------------------------------------------------------------------------
    "ETL": ["etl", "elt", "data pipelines", "data pipeline"],
    "Airflow": ["airflow", "apache airflow"],
    "dbt": ["dbt"],
    "Snowflake": ["snowflake"],
    "Data Warehousing": ["data warehousing", "data warehouse", "bigquery", "redshift", "data modeling"],
    "Hadoop": ["hadoop", "hive", "hdfs"],
    "BI Tools": ["bi tools", "power bi", "tableau", "looker"],
    "Excel": ["excel", "advanced excel"],
    # --- AI / ML ---------------------------------------------------------------------
    "Recommendation Systems": ["recommendation systems", "recommender systems", "recsys"],
    "Reinforcement Learning": ["reinforcement learning"],
    "Generative AI": ["generative ai", "genai", "gen ai", "diffusion models"],
    # --- agentic AI ------------------------------------------------------------------
    "AI Agents": ["ai agents", "agentic ai", "agentic workflows", "agentic systems", "multi-agent systems",
                  "multi-agent", "autonomous agents", "tool calling", "function calling"],
    "LangChain": ["langchain"],
    "LangGraph": ["langgraph"],
    "RAG": ["rag", "retrieval augmented generation", "retrieval-augmented generation", "llamaindex"],
    "Vector Databases": ["vector databases", "vector database", "vector db", "pinecone", "weaviate", "faiss",
                         "chromadb", "pgvector", "qdrant"],
    "Prompt Engineering": ["prompt engineering", "prompt design"],
    "LLM Evaluation": ["llm evaluation", "llm evals", "evals", "llm-as-judge"],
    "Fine-tuning": ["fine-tuning", "fine tuning", "finetuning", "lora", "peft", "qlora"],
    "MCP": ["mcp", "model context protocol"],
    # --- blockchain / web3 ---------------------------------------------------------------
    "Blockchain": ["blockchain", "hyperledger", "distributed ledger"],
    "Solidity": ["solidity"],
    "Ethereum": ["ethereum", "evm"],
    "Bitcoin": ["bitcoin", "btc", "lightning network", "bitcoin core"],
    "Smart Contracts": ["smart contracts", "smart contract", "hardhat", "foundry", "truffle"],
    "Web3": ["web3", "web3.js", "ethers.js", "dapps", "dapp"],
    "DeFi": ["defi", "decentralized finance", "amm"],
    # --- testing -------------------------------------------------------------------------
    "Test Automation": ["test automation", "automation testing", "sdet", "automated testing"],
    "Selenium": ["selenium", "webdriver"],
    "Cypress": ["cypress"],
    "Playwright": ["playwright"],
    "Unit Testing": ["unit testing", "pytest", "junit", "jest", "tdd"],
    "API Testing": ["api testing", "postman", "rest assured"],
    "Performance Testing": ["performance testing", "load testing", "jmeter", "gatling"],
    # --- delivery & leadership --------------------------------------------------------------
    "Stakeholder Management": ["stakeholder management", "client-facing", "customer-facing", "client communication"],
    "Data Integration": ["data integration", "system integration", "api integrations", "third-party integrations"],
    "Solution Architecture": ["solution architecture", "solutions architecture", "technical consulting", "pre-sales"],
    "Team Leadership": ["team leadership", "people management", "mentoring", "engineering management", "led a team"],
    "Agile": ["agile", "scrum", "kanban", "jira"],
}

# Skills that partially satisfy a requirement (credit 0.5). Keys are the *required* skill.
RELATED: dict[str, set[str]] = {
    "Deep Learning": {"PyTorch", "TensorFlow", "Transformers", "Computer Vision", "NLP"},
    "Machine Learning": {"Scikit-learn", "Deep Learning", "PyTorch", "TensorFlow"},
    "PyTorch": {"TensorFlow"},
    "TensorFlow": {"PyTorch"},
    "LLMs": {"Transformers", "NLP", "RAG", "AI Agents", "Generative AI"},
    "Transformers": {"LLMs", "NLP"},
    "NLP": {"Transformers", "LLMs"},
    "Generative AI": {"LLMs", "Prompt Engineering"},
    "GCP": {"AWS", "Azure"},
    "AWS": {"GCP", "Azure"},
    "Azure": {"AWS", "GCP"},
    "Kubernetes": {"Docker"},
    "MLOps": {"Docker", "CI/CD", "Kubernetes"},
    "Django": {"Flask", "FastAPI"},
    "Flask": {"Django", "FastAPI"},
    "FastAPI": {"Flask", "Django"},
    # agentic AI
    "AI Agents": {"LangGraph", "LangChain", "LLMs", "MCP"},
    "LangGraph": {"LangChain", "AI Agents"},
    "LangChain": {"LangGraph", "RAG"},
    "RAG": {"Vector Databases", "LangChain", "LLMs"},
    "Vector Databases": {"RAG", "Elasticsearch"},
    "Prompt Engineering": {"LLMs", "LLM Evaluation"},
    "LLM Evaluation": {"Prompt Engineering", "LLMs"},
    "Fine-tuning": {"Transformers", "PyTorch"},
    "MCP": {"AI Agents"},
    # blockchain
    "Blockchain": {"Ethereum", "Bitcoin", "Solidity", "Smart Contracts"},
    "Ethereum": {"Solidity", "Smart Contracts", "Blockchain"},
    "Solidity": {"Smart Contracts", "Ethereum"},
    "Smart Contracts": {"Solidity", "Ethereum"},
    "Bitcoin": {"Blockchain", "Cryptography"},
    "Web3": {"Ethereum", "Blockchain", "Smart Contracts"},
    "DeFi": {"Smart Contracts", "Ethereum"},
    # languages & frameworks
    "JavaScript": {"TypeScript"},
    "TypeScript": {"JavaScript"},
    "React": {"Next.js", "Vue.js", "Angular", "React Native"},
    "Next.js": {"React"},
    "Angular": {"React", "Vue.js"},
    "Vue.js": {"React", "Angular"},
    "Node.js": {"TypeScript", "JavaScript"},
    "Java": {"Kotlin", "C#", "Scala"},
    "Spring Boot": {"Java"},
    "Kotlin": {"Java", "Android"},
    "C#": {"Java", ".NET"},
    ".NET": {"C#"},
    "Go": {"Rust", "C++"},
    "Rust": {"C++", "Go"},
    "C++": {"Rust"},
    "Scala": {"Java", "Spark"},
    "Kafka": {"RabbitMQ"},
    "RabbitMQ": {"Kafka"},
    "MongoDB": {"SQL"},
    "SQL": {"MongoDB"},
    "Microservices": {"System Design", "REST APIs", "Distributed Systems"},
    "System Design": {"Microservices", "Distributed Systems"},
    "Distributed Systems": {"System Design", "Microservices"},
    "gRPC": {"REST APIs"},
    "GraphQL": {"REST APIs"},
    # mobile
    "Android": {"Kotlin", "Flutter", "React Native"},
    "iOS": {"Swift", "Flutter", "React Native"},
    "Swift": {"iOS"},
    "Flutter": {"React Native", "Android", "iOS"},
    "React Native": {"React", "Flutter"},
    # cloud / devops / sre
    "Terraform": {"Ansible", "Kubernetes"},
    "Ansible": {"Terraform"},
    "Observability": {"Incident Response"},
    "Serverless": {"AWS", "GCP", "Azure"},
    "CI/CD": {"Git"},
    # security
    "SIEM": {"SOC Operations", "Incident Response"},
    "SOC Operations": {"SIEM", "Incident Response"},
    "Incident Response": {"SIEM", "SOC Operations"},
    "Penetration Testing": {"Application Security", "Burp Suite", "OWASP"},
    "Application Security": {"OWASP", "Penetration Testing"},
    "OWASP": {"Application Security", "Penetration Testing"},
    "Burp Suite": {"Penetration Testing"},
    "Cloud Security": {"AWS", "IAM", "Network Security"},
    "Network Security": {"Zero Trust", "Networking"},
    "Zero Trust": {"Network Security", "IAM"},
    "Threat Modeling": {"Application Security"},
    "IAM": {"Cloud Security"},
    # data
    "Airflow": {"dbt", "ETL"},
    "dbt": {"SQL", "Airflow"},
    "ETL": {"Airflow", "Spark", "dbt"},
    "Snowflake": {"Data Warehousing"},
    "Data Warehousing": {"Snowflake", "SQL"},
    "Spark": {"Hadoop", "Scala"},
    "Hadoop": {"Spark"},
    "BI Tools": {"Data Analysis", "Excel"},
    "Data Analysis": {"Pandas", "BI Tools"},
    # testing
    "Playwright": {"Cypress", "Selenium"},
    "Cypress": {"Playwright", "Selenium"},
    "Selenium": {"Playwright", "Cypress"},
    "Test Automation": {"Selenium", "Playwright", "Cypress"},
    "API Testing": {"Test Automation", "REST APIs"},
    # delivery
    "Solution Architecture": {"System Design"},
    "Team Leadership": {"Agile"},
}

_ALIAS_TO_CANONICAL = {a: c for c, aliases in SKILL_ALIASES.items() for a in aliases}
_ALIAS_TO_CANONICAL.update({c.lower(): c for c in SKILL_ALIASES})
# Very short aliases are too ambiguous for free-text scanning ("ts", "cv" = curriculum
# vitae, "dl"...), so only a few safe two-letter ones are scanned.
_SAFE_SHORT = {"ml", "js", "c#"}
_SCAN_ALIASES = sorted((a for a in _ALIAS_TO_CANONICAL if len(a) > 2 or a in _SAFE_SHORT),
                       key=len, reverse=True)
_SCAN_RE = re.compile(
    r"(?<![A-Za-z0-9+#])(" + "|".join(re.escape(a) for a in _SCAN_ALIASES) + r")(?![A-Za-z0-9+#])",
    re.IGNORECASE,
)


def normalize_skill(skill: str) -> str:
    key = skill.strip().lower()
    return _ALIAS_TO_CANONICAL.get(key, skill.strip())


def normalize_skills(skills: list[str]) -> list[str]:
    seen: dict[str, None] = {}
    for s in skills:
        if s and s.strip():
            seen.setdefault(normalize_skill(s), None)
    return list(seen)


_URL_RE = re.compile(r"(https?://)?(www\.)?[\w-]+\.(com|io|org|dev|net|in)/\S*", re.I)
_EMAIL_RE = re.compile(r"\S+@\S+")


def extract_skills_from_text(text: str) -> list[str]:
    text = _EMAIL_RE.sub(" ", _URL_RE.sub(" ", text))  # "github.com/x" is not the skill "Git"
    found = {_ALIAS_TO_CANONICAL[m.group(1).lower()] for m in _SCAN_RE.finditer(text)}
    return sorted(found)


@dataclass
class SkillMatch:
    matched: list[str] = field(default_factory=list)
    partial: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    nice_matched: list[str] = field(default_factory=list)
    coverage: float = 0.0  # 0..1

    def as_dict(self) -> dict:
        return {
            "matched": self.matched, "partial": self.partial, "missing": self.missing,
            "nice_to_have_matched": self.nice_matched, "coverage": round(self.coverage, 3),
        }


def match_skills(candidate: list[str], required: list[str], nice: list[str] | None = None) -> SkillMatch:
    cand = set(normalize_skills(candidate))
    req = normalize_skills(required)
    result = SkillMatch()
    credit = 0.0
    for skill in req:
        if skill in cand:
            result.matched.append(skill)
            credit += 1
        elif RELATED.get(skill, set()) & cand:
            result.partial.append(skill)
            credit += 0.5
        else:
            result.missing.append(skill)
    result.nice_matched = [s for s in normalize_skills(nice or []) if s in cand]
    result.coverage = credit / len(req) if req else 1.0
    return result


def semantic_similarity(job_text: str, resume_text: str) -> float:
    """TF-IDF cosine similarity with skill canonicalisation applied to both texts."""

    def canon(t: str) -> str:
        return t + " " + " ".join(s.replace(" ", "_") for s in extract_skills_from_text(t))

    try:
        m = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform(
            [canon(job_text), canon(resume_text)]
        )
        return float(cosine_similarity(m[0:1], m[1:2])[0, 0])
    except ValueError:  # empty vocabulary
        return 0.0
