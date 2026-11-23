"""Ajoute des compétences à data/reference/skills.json sans casser le fichier."""
import json
from pathlib import Path

PATH = Path("data/reference/skills.json")

NEW = {
    # Web
    "Next.js": ["next.js", "nextjs"],
    "Tailwind CSS": ["tailwind css", "tailwindcss", "tailwind"],
    "Bootstrap": ["bootstrap"],
    "Redux": ["redux"],
    "Express": ["express.js", "expressjs"],
    "REST API": ["rest api", "api rest", "restful"],
    "Postman": ["postman"],
    "Figma": ["figma"],
    "GitHub Actions": ["github actions"],
    "JWT": ["jwt"],
    "GraphQL": ["graphql"],
    "Webpack": ["webpack"],
    "Sass": ["sass", "scss"],
    # Cybersécurité
    "Pentest": ["pentest", "test d'intrusion", "tests d'intrusion", "penetration testing"],
    "OWASP": ["owasp"],
    "Kali Linux": ["kali linux", "kali"],
    "Metasploit": ["metasploit"],
    "Burp Suite": ["burp suite", "burpsuite"],
    "Nmap": ["nmap"],
    "Nessus": ["nessus"],
    "Wireshark": ["wireshark"],
    "SIEM": ["siem"],
    "Splunk": ["splunk"],
    "Wazuh": ["wazuh"],
    "Firewall": ["firewall", "pare-feu", "pare feu"],
    "IDS/IPS": ["ids/ips", "ids", "ips"],
    "VPN": ["vpn"],
    "pfSense": ["pfsense"],
    "iptables": ["iptables"],
    "Fail2ban": ["fail2ban"],
    "Lynis": ["lynis"],
    "Scapy": ["scapy"],
    "ISO 27001": ["iso 27001", "iso27001"],
    "NIST": ["nist"],
    "RGPD": ["rgpd", "gdpr"],
    "SOC": ["soc"],
    "CTF": ["ctf"],
    # Réseaux et systèmes
    "TCP/IP": ["tcp/ip"],
    "DNS": ["dns"],
    "DHCP": ["dhcp"],
    "VLAN": ["vlan"],
    "Cisco": ["cisco"],
    "Active Directory": ["active directory"],
    "Windows Server": ["windows server"],
    "PowerShell": ["powershell"],
    "Bash": ["bash"],
    "VirtualBox": ["virtualbox"],
    "VMware": ["vmware"],
}

# Correction : le mot français « tableau » (tableau de bord) n'est pas le logiciel
OVERRIDE = {"Tableau": ["tableau software", "tableau desktop", "tableau public"]}

data = json.loads(PATH.read_text(encoding="utf-8"))
added = [k for k in NEW if k not in data]
data.update({k: v for k, v in NEW.items() if k not in data})
data.update(OVERRIDE)
PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{len(added)} compétences ajoutées, total : {len(data)}")