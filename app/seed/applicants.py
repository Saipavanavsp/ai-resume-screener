"""20 fictional applicants with full resumes.

`expect` lists the job categories a sensible matcher should put in this
person's top results; the test-suite uses it to check matching quality.
"""
from __future__ import annotations

import zlib
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Job:
    title: str
    company: str
    period: str
    bullets: tuple[str, ...]


@dataclass(frozen=True)
class Persona:
    name: str
    headline: str
    location: str
    years: float
    summary: str
    skills: tuple[str, ...]
    experience: tuple[Job, ...]
    education: tuple[str, ...]
    projects: tuple[str, ...] = ()
    certifications: tuple[str, ...] = ()
    expect: tuple[str, ...] = field(default_factory=tuple)

    @property
    def email(self) -> str:
        first, *rest = self.name.lower().replace(".", "").split()
        return f"{first}.{rest[-1]}@example.com"

    @property
    def file_name(self) -> str:
        return self.name.replace(" ", "_") + "_Resume.pdf"


P, J = Persona, Job
APPLICANTS: list[Persona] = [
    P("Aarav Mehta", "Final-year B.Tech CSE student, aspiring SDE", "Pune", 0,
      "Computer-science graduate (2026) who loves data structures and building backend services. "
      "400+ LeetCode problems solved; two internships in product teams.",
      ("Java", "Python", "Data Structures & Algorithms", "OOP", "SQL", "Git", "REST APIs", "Linux"),
      (J("Software Engineering Intern", "Coralstack Systems", "May 2025 - Jul 2025",
         ("Built a REST API in Java for supplier search, cutting lookup time by 30%",
          "Wrote unit tests with JUnit and fixed 25 production bugs")),
       J("Backend Intern", "a Pune fintech startup", "Dec 2024 - Feb 2025",
         ("Wrote SQL reports and a Python script that automated daily reconciliation",))),
      ("B.Tech, Computer Science, College of Engineering Pune, 2026 (CGPA 8.7)",),
      ("Library management system in Java with OOP design patterns",
       "Competitive programming: CodeChef 4-star, 400+ LeetCode problems"),
      expect=("Software Engineering", "Backend")),
    P("Diya Krishnan", "SDE II, Java microservices", "Bengaluru", 3.5,
      "Backend engineer with 3.5 years building payment microservices in Java and Spring Boot on Kafka.",
      ("Java", "Spring Boot", "Microservices", "Kafka", "Redis", "PostgreSQL", "REST APIs", "Docker",
       "System Design", "Data Structures & Algorithms"),
      (J("Software Engineer II", "Kestrelpay", "Jan 2024 - Present",
         ("Own the settlement service processing 2M UPI transactions a day (Java, Spring Boot, Kafka)",
          "Designed idempotent payment APIs; reduced duplicate charges to zero",
          "Introduced Redis caching, cutting p99 latency from 420 ms to 90 ms")),
       J("Software Engineer", "Kiln & Code", "Jul 2022 - Dec 2023",
         ("Built REST APIs in Spring Boot for a US retail client", "Containerised services with Docker"))),
      ("B.E., Information Science, RV College of Engineering, 2022",),
      expect=("Backend", "Software Engineering")),
    P("Kabir Malhotra", "Senior backend engineer, Go and distributed systems", "Gurugram", 7,
      "Senior engineer who has spent 7 years building high-throughput services in Golang, gRPC and Kafka.",
      ("Golang", "gRPC", "Kafka", "Distributed Systems", "Microservices", "Kubernetes", "PostgreSQL", "Redis",
       "System Design", "Observability"),
      (J("Senior Software Engineer", "Banyan Logistics Tech", "Mar 2022 - Present",
         ("Lead the routing platform team: 14 Go microservices, 40k requests/second",
          "Designed a sharded order store on PostgreSQL with zero-downtime migration",
          "Mentored 5 engineers; ran system design reviews")),
       J("Software Engineer", "Jackfruit Foods Tech", "Jun 2019 - Feb 2022",
         ("Built the dispatch service in Go with gRPC", "Moved event processing to Kafka"))),
      ("B.Tech, Computer Science, NIT Kurukshetra, 2019",),
      expect=("Backend", "Software Engineering")),
    P("Ishaan Verma", "Full-stack MERN developer", "Noida", 2,
      "Full-stack developer with 2 years shipping MERN applications end to end.",
      ("MongoDB", "Express.js", "React", "Node.js", "JavaScript", "TypeScript", "Redux", "REST APIs", "Git"),
      (J("Full Stack Developer", "Brightwater Edu", "Feb 2024 - Present",
         ("Built the live-class scheduling app in React, Node.js and MongoDB",
          "Migrated the frontend to TypeScript and Redux Toolkit")),
       J("Junior Web Developer", "a Noida digital agency", "Jan 2023 - Jan 2024",
         ("Built 10+ client websites in React",))),
      ("BCA, Amity University, 2022",), ("Open-source contributor to a React form library",),
      expect=("Full Stack", "Frontend")),
    P("Ananya Bose", "Senior frontend engineer, React and Next.js", "Bengaluru", 6,
      "Frontend specialist with 6 years building fast, accessible React and Next.js applications.",
      ("React", "Next.js", "TypeScript", "JavaScript", "Redux", "GraphQL", "HTML", "CSS", "Jest", "Playwright"),
      (J("Senior Frontend Engineer", "Monsoon Commerce", "Apr 2022 - Present",
         ("Led the checkout rewrite in Next.js; conversion up 8%",
          "Built a design-system component library used by 9 teams",
          "Cut Largest Contentful Paint from 4.1 s to 1.6 s")),
       J("Frontend Engineer", "Sandalwood Streaming", "Jul 2019 - Mar 2022",
         ("Built the web video player UI in React and GraphQL",))),
      ("B.Tech, Electronics, Jadavpur University, 2019",),
      expect=("Frontend", "Full Stack")),
    P("Rohit Naidu", "Android developer, Kotlin and Jetpack Compose", "Hyderabad", 3,
      "Android engineer with 3 years shipping consumer apps with Kotlin and Jetpack Compose.",
      ("Android", "Kotlin", "Jetpack Compose", "REST APIs", "Unit Testing", "Git", "CI/CD", "Flutter"),
      (J("Android Developer", "Hornbill Travel Tech", "Mar 2023 - Present",
         ("Rebuilt the booking flow in Jetpack Compose; crash rate down 60%",
          "Set up CI/CD with GitHub Actions for weekly releases")),
       J("Mobile Developer", "Peacock Pixel Games", "Jun 2022 - Feb 2023",
         ("Built a Flutter companion app for a multiplayer game",))),
      ("B.Tech, CSE, JNTU Hyderabad, 2022",), expect=("Mobile",)),
    P("Fatima Sheikh", "SDET, Playwright and API automation", "Chennai", 3,
      "SDET with 3 years building test automation in TypeScript and Java.",
      ("Test Automation", "Playwright", "Selenium", "TypeScript", "Java", "API Testing", "Postman", "CI/CD",
       "Performance Testing"),
      (J("SDET", "Turmeric Retail Cloud", "Aug 2023 - Present",
         ("Built a Playwright suite of 600 end-to-end tests running on every pull request",
          "Automated API testing with Postman and REST Assured", "Ran JMeter load tests before Diwali sales")),
       J("QA Engineer", "Kiln & Code", "Jul 2022 - Jul 2023", ("Wrote Selenium tests in Java",))),
      ("B.E., IT, Anna University, 2022",), certifications=("ISTQB Foundation Level",),
      expect=("QA & Test Automation",)),
    P("Arjun Pillai", "DevOps and AWS cloud engineer", "Kochi", 5,
      "DevOps engineer with 5 years automating AWS infrastructure with Terraform and Kubernetes.",
      ("AWS", "Terraform", "Kubernetes", "Docker", "CI/CD", "Jenkins", "Linux", "Bash", "Ansible", "Prometheus",
       "Python"),
      (J("Senior DevOps Engineer", "Mangrove CloudOps", "Jan 2023 - Present",
         ("Migrated 30 client workloads to AWS EKS using Terraform modules",
          "Built CI/CD pipelines in GitHub Actions and Jenkins", "Cut cloud spend 28% with rightsizing")),
       J("DevOps Engineer", "Kiln & Code", "Jun 2020 - Dec 2022",
         ("Managed Linux servers with Ansible", "Set up Prometheus and Grafana monitoring"))),
      ("B.Tech, Mechanical Engineering, CUSAT, 2020",),
      certifications=("AWS Certified Solutions Architect - Associate", "Certified Kubernetes Administrator"),
      expect=("Cloud & DevOps", "Site Reliability")),
    P("Meghna Rao", "Staff site reliability engineer", "Hyderabad", 9,
      "SRE with 9 years keeping large-scale systems reliable; owns SLOs, incident response and observability.",
      ("SRE", "Kubernetes", "Linux", "Observability", "Prometheus", "Grafana", "Go", "Python",
       "Incident Response", "Terraform", "Distributed Systems", "Networking"),
      (J("Staff SRE", "Quartzline Telecom Cloud", "Feb 2021 - Present",
         ("Defined SLOs for 120 services; availability up from 99.5% to 99.95%",
          "Led incident response and blameless postmortems", "Built a Go auto-remediation tool that removed 40% of pages")),
       J("SRE", "Cobalt Harbor Telecom", "Jul 2016 - Jan 2021", ("Ran Kubernetes clusters for the 5G core",))),
      ("B.Tech, ECE, Osmania University, 2016",), expect=("Site Reliability", "Cloud & DevOps")),
    P("Sanjay Kulkarni", "SOC analyst (L2), SIEM and incident response", "Pune", 2,
      "Security analyst with 2 years in a 24x7 SOC, triaging alerts in Splunk and handling incidents.",
      ("SIEM", "Splunk", "SOC Operations", "Incident Response", "Network Security", "Linux", "Python",
       "Threat Hunting", "Malware Analysis"),
      (J("SOC Analyst L2", "Vajra Shield Security", "Jun 2024 - Present",
         ("Triage 150+ alerts a shift in Splunk SIEM for 12 bank customers",
          "Led incident response for a ransomware attempt; contained within 40 minutes",
          "Wrote Python scripts to enrich alerts with threat intelligence")),
       J("SOC Analyst L1", "Ridgeline SecOps", "Jun 2023 - May 2024", ("Monitored firewall and IDS/IPS alerts",))),
      ("B.Sc, Computer Science, Fergusson College, 2023",), certifications=("CompTIA Security+",),
      expect=("Cybersecurity",)),
    P("Nikita Desai", "Penetration tester and AppSec engineer", "Bengaluru", 5,
      "Offensive-security engineer with 5 years of web, API and network penetration testing.",
      ("Penetration Testing", "Burp Suite", "OWASP Top 10", "Application Security", "Network Security",
       "Python", "Linux", "Threat Modeling", "Cloud Security"),
      (J("Senior Security Consultant", "Granite Vault Security", "Mar 2022 - Present",
         ("Led 60+ VAPT engagements for fintech and healthtech clients",
          "Found 14 critical vulnerabilities including an auth bypass in a payments API",
          "Ran threat modeling workshops with client engineering teams")),
       J("Security Analyst", "Saltmarsh Security Labs", "Jul 2020 - Feb 2022",
         ("Web application penetration testing with Burp Suite and Metasploit",))),
      ("B.E., Computer Engineering, VJTI Mumbai, 2020",), certifications=("OSCP", "CEH"),
      expect=("Cybersecurity",)),
    P("Varun Chatterjee", "Data engineer, Spark and Airflow", "Kolkata", 4,
      "Data engineer with 4 years building batch and streaming pipelines.",
      ("Python", "SQL", "Spark", "Airflow", "Kafka", "Snowflake", "dbt", "AWS", "ETL", "Data Warehousing"),
      (J("Data Engineer", "Jharna Data Systems", "Jan 2023 - Present",
         ("Built PySpark pipelines processing 3 TB a day into the lakehouse",
          "Orchestrated 200 Airflow DAGs; added data-quality checks", "Modelled marts in dbt on Snowflake")),
       J("Associate Data Engineer", "Copperkite Media", "Jul 2021 - Dec 2022",
         ("Built Kafka streaming ETL for ad events",))),
      ("B.Tech, IT, Jadavpur University, 2021",), expect=("Data Engineering",)),
    P("Shreya Iyengar", "Data analyst, SQL and Power BI", "Chennai", 1,
      "Data analyst with 1 year of experience turning sales data into dashboards and insights.",
      ("SQL", "Excel", "Power BI", "Tableau", "Python", "Pandas", "Statistics", "Data Analysis"),
      (J("Data Analyst", "Saffron Orbit Analytics", "Jun 2025 - Present",
         ("Built Power BI dashboards used by 40 store managers",
          "Wrote SQL to analyse promotions; found a 6% margin leak", "Ran A/B testing analysis in Python")),),
      ("B.Sc, Statistics, Madras Christian College, 2025",),
      expect=("Data Science & Analytics",)),
    P("Aditya Saxena", "Machine learning engineer, PyTorch and MLOps", "Bengaluru", 4,
      "ML engineer with 4 years training and deploying deep learning models.",
      ("Python", "PyTorch", "Machine Learning", "Deep Learning", "Computer Vision", "MLOps", "MLflow", "Docker",
       "Kubernetes", "AWS", "Scikit-learn"),
      (J("Machine Learning Engineer", "Tamarind Health AI", "Apr 2023 - Present",
         ("Trained PyTorch models for chest X-ray triage (AUC 0.94)",
          "Built an MLflow + Kubernetes pipeline for retraining and deployment")),
       J("Data Scientist", "Cinder Analytics AI", "Jul 2021 - Mar 2023",
         ("Built demand-forecasting models with scikit-learn",))),
      ("M.Tech, AI, IIIT Hyderabad, 2021",), expect=("AI / ML",)),
    P("Tanvi Joshi", "Agentic AI engineer, LangGraph and RAG", "Bengaluru", 2,
      "AI engineer with 2 years building production LLM agents and retrieval systems.",
      ("Python", "LangGraph", "LangChain", "AI Agents", "RAG", "Vector Databases", "pgvector", "Prompt Engineering",
       "LLM Evaluation", "MCP", "FastAPI", "Docker"),
      (J("AI Engineer", "Kalpa Agents", "Jan 2025 - Present",
         ("Built multi-agent workflows in LangGraph that automate invoice processing for 30 customers",
          "Designed RAG over pgvector with hybrid search; answer accuracy up from 71% to 89%",
          "Wrote LLM evals and prompt-injection guardrails; exposed tools over MCP")),
       J("Software Engineer", "Pebblestone HR Tech", "Jul 2024 - Dec 2024",
         ("Built FastAPI services and an LLM resume parser",))),
      ("B.Tech, CSE, PES University, 2024",),
      ("Open-source: contributor to a LangGraph agent-evaluation toolkit",),
      expect=("Agentic AI",)),
    P("Raghav Menon", "Principal AI research scientist", "Bengaluru", 12,
      "Research scientist with 12 years in deep learning; PhD in machine learning; 20+ papers on transformers.",
      ("Deep Learning", "PyTorch", "Transformers", "LLMs", "Reinforcement Learning", "NLP", "Fine-tuning",
       "Statistics", "Python", "Team Leadership"),
      (J("Principal Research Scientist", "Indigo Lattice AI", "Jan 2022 - Present",
         ("Lead pre-training of Indic-language LLMs on 2,000 GPUs", "Lead a team of 9 researchers")),
       J("Senior Research Scientist", "an industrial research lab", "Aug 2014 - Dec 2021",
         ("Published 20+ papers on transformers and reinforcement learning",))),
      ("PhD, Machine Learning, IISc Bangalore, 2014",), expect=("AI / ML", "Agentic AI")),
    P("Zoya Khan", "Smart contract engineer, Solidity and DeFi", "Mumbai", 3,
      "Blockchain developer with 3 years writing and auditing Solidity smart contracts.",
      ("Solidity", "Ethereum", "Smart Contracts", "Hardhat", "Foundry", "DeFi", "Web3", "ethers.js", "TypeScript",
       "React"),
      (J("Smart Contract Engineer", "Ledgerleaf Labs", "May 2023 - Present",
         ("Wrote audited ERC-20 and ERC-4626 vaults holding $40M", "Built Foundry fuzz tests with 98% coverage")),
       J("Web3 Developer", "a Mumbai NFT studio", "Jan 2023 - Apr 2023", ("Built a React dApp with ethers.js",))),
      ("B.Tech, CSE, NMIMS, 2022",), expect=("Blockchain & Web3",)),
    P("Daniel Fernandes", "Bitcoin and Lightning protocol developer, Rust", "Goa", 6,
      "Protocol engineer with 6 years on Bitcoin and Lightning Network infrastructure in Rust and C++.",
      ("Bitcoin", "Lightning Network", "Rust", "C++", "Cryptography", "Distributed Systems", "Networking", "Linux",
       "Blockchain"),
      (J("Senior Protocol Engineer", "Firefly Ledger", "Feb 2022 - Present",
         ("Built Lightning channel management in Rust handling 50k payments a day",
          "Implemented PSBT signing flows with hardware wallets")),
       J("Software Engineer", "Satoshi Lane Labs", "Jun 2019 - Jan 2022",
         ("Contributed to an open-source Bitcoin wallet in C++",))),
      ("B.E., Computer Engineering, Goa College of Engineering, 2019",), expect=("Blockchain & Web3",)),
    P("Priyanka Sen", "Forward deployed engineer", "Bengaluru", 3,
      "Customer-facing engineer with 3 years deploying a data platform inside enterprise customers.",
      ("Python", "SQL", "TypeScript", "Data Integration", "Stakeholder Management", "REST APIs", "AWS", "Docker",
       "LLMs"),
      (J("Forward Deployed Engineer", "Hexaloom Platforms", "Mar 2023 - Present",
         ("Embedded with 6 enterprise customers to integrate SAP, Salesforce and Postgres data",
          "Built customer-specific workflows in Python and TypeScript in days",
          "Client-facing lead for a bank's LLM document-search pilot")),
       J("Solutions Engineer", "Kiln & Code", "Jul 2022 - Feb 2023", ("Built API integrations for clients",))),
      ("B.Tech, CSE, IIIT Delhi, 2022",), expect=("Forward Deployed Engineering",)),
    P("Vikram Sethi", "Engineering manager, backend platforms", "Mumbai", 11,
      "Engineering leader with 11 years of experience, the last 4 managing backend teams of 8-15 engineers.",
      ("Team Leadership", "People Management", "Agile", "System Design", "Distributed Systems", "Microservices",
       "Java", "AWS", "Stakeholder Management"),
      (J("Engineering Manager", "Stonepath Bank Digital", "Jan 2022 - Present",
         ("Manage 3 teams (14 engineers) running core-banking microservices",
          "Hired 9 engineers; introduced quarterly planning in Agile")),
       J("Technical Lead", "Kestrelpay", "Jun 2018 - Dec 2021", ("Led system design of the payouts platform",)),
       J("Software Engineer", "Kiln & Code", "Jul 2014 - May 2018", ("Built Java services",))),
      ("B.E., Computer Engineering, Mumbai University, 2014",), expect=("Engineering Management", "Backend")),
]

assert len(APPLICANTS) == 20


def resume_lines(p: Persona) -> list[str]:
    lines = [f"# {p.name}", p.headline, f"{p.email} | +91 98{zlib.crc32(p.name.encode()) % 10**8:08d} | {p.location}",
             "## Summary", p.summary, "## Skills", ", ".join(p.skills), "## Experience"]
    for job in p.experience:
        lines += [f"{job.title}, {job.company} ({job.period})", *[f"- {b}" for b in job.bullets], ""]
    if p.projects:
        lines += ["## Projects", *[f"- {x}" for x in p.projects]]
    lines += ["## Education", *p.education]
    if p.certifications:
        lines += ["## Certifications", *[f"- {x}" for x in p.certifications]]
    return lines
