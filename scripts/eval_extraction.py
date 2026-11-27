"""Évalue l'extraction. Usage : python -m scripts.eval_extraction"""
import json
import unicodedata
from pathlib import Path

from backend.services.build_profile import extract_name
from backend.services.cv_parser import clean_text, extract_text
from backend.services.llm_extractor import extract_projects
from backend.services.section_splitter import split_sections
from backend.services.skill_extractor import extract_skills

GOLD = {
    "data/cvs/cv_dev_web_test.pdf": {
        "name": "Yasmine El Idrissi",
        "skills": ["JavaScript", "TypeScript", "PHP", "Python", "Java", "HTML", "CSS", "SQL",
                   "React", "Next.js", "Angular", "Tailwind CSS", "Bootstrap", "Redux",
                   "Node.js", "Express", "Laravel", "Spring Boot", "FastAPI", "REST API",
                   "MySQL", "PostgreSQL", "MongoDB", "Git", "Docker", "Postman", "Figma",
                   "Jira", "CI/CD", "Linux", "Agile", "Scrum", "GitHub Actions", "JWT"],
        "projects": ["Plateforme de reservation de salles de sport (projet de fin d'annee)",
                     "Site e-commerce de produits artisanaux marocains",
                     "Application de gestion de taches collaborative",
                     "Portfolio personnel"],
    },
    "data/cvs/cv_cybersecurite_test.pdf": {
        "name": "Omar Benjelloun",
        "skills": ["Python", "C", "Java", "SQL", "Bash", "Cybersécurité", "Pentest", "OWASP",
                   "Kali Linux", "Metasploit", "Burp Suite", "Nmap", "Wireshark", "SIEM", "Splunk",
                   "Wazuh", "Firewall", "IDS/IPS", "VPN", "TCP/IP", "DNS", "DHCP", "VLAN",
                   "Routage", "Cisco", "pfSense", "Linux", "Windows Server", "Active Directory",
                   "PowerShell", "Git", "Docker", "VirtualBox", "VMware", "AWS", "Ansible",
                   "ISO 27001", "NIST", "RGPD", "Nessus", "Scapy", "Fail2ban", "Lynis",
                   "iptables", "SOC", "CTF"],
        "projects": ["Laboratoire de tests d'intrusion virtualise",
                     "Supervision de securite avec un SIEM",
                     "Scanner de ports et detecteur d'anomalies reseau",
                     "Durcissement d'un serveur Linux"],
    },
    # À annoter par toi, à la main, en lisant le PDF :
    "data/cvs/cv_test.pdf": {"name": None, "skills": [], "projects": []},
}


def norm(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower().strip()


def prf(pred, gold):
    tp = len(pred & gold)
    p = tp / len(pred) if pred else 0.0
    r = tp / len(gold) if gold else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


results = {}
for path, gold in GOLD.items():
    print(f"\n=== {path} ===")
    if not gold["skills"]:
        print("Annotation à compléter : ignoré.")
        continue
    text = clean_text(extract_text(path))
    sections = split_sections(text)

    pred_s = {norm(s): s for s in extract_skills(text)}
    gold_s = {norm(s): s for s in gold["skills"]}
    p, r, f = prf(set(pred_s), set(gold_s))
    print(f"Compétences : précision {p:.0%}, rappel {r:.0%}, F1 {f:.0%}")
    print("  Faux positifs :", [pred_s[k] for k in set(pred_s) - set(gold_s)] or "-")
    print("  Oubliées      :", [gold_s[k] for k in set(gold_s) - set(pred_s)] or "-")

    pred_p = {norm(t) for t in extract_projects(sections.get("projets", ""))}
    gold_p = {norm(t) for t in gold["projects"]}
    pp, pr, pf = prf(pred_p, gold_p)
    print(f"Projets     : précision {pp:.0%}, rappel {pr:.0%}, F1 {pf:.0%}")

    name = extract_name(sections.get("entete", ""))
    print(f"Nom         : {'correct' if name == gold['name'] else 'faux : ' + str(name)}")
    results[path] = {"skills_f1": f, "skills_p": p, "skills_r": r,
                     "projects_f1": pf, "name_ok": name == gold["name"]}

Path("data/evaluation").mkdir(parents=True, exist_ok=True)
Path("data/evaluation/results_extraction.json").write_text(
    json.dumps(results, indent=2), encoding="utf-8")