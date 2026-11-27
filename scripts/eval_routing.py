"""Évalue le routage d'intentions.
Usage : python -m scripts.eval_routing [fichier_json_de_test]"""
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

from backend.agent.router import _llm_intent, classify_intent, keyword_fallback

# (phrase, intention attendue ou tuple d'intentions acceptables, catégorie)
SET = [
    ("Analyse mon CV.", "analyze_cv", "standard"),
    ("Trouve-moi des stages adaptés à mon profil.", "find_jobs", "standard"),
    ("Quelles compétences me manquent pour devenir AI Engineer ?", "skills_gap", "standard"),
    ("Compare mon profil avec cette offre.", ("skills_gap", "find_jobs"), "ambigu"),
    ("Construis-moi une roadmap pour trouver un stage en Data Engineering.", "roadmap", "standard"),
    ("Quelles sont les trois meilleures offres pour mon profil ?", "find_jobs", "standard"),
    ("Peux-tu résumer mon CV ?", "analyze_cv", "standard"),
    ("Qu'est-ce que tu as compris de mon profil ?", "analyze_cv", "standard"),
    ("Je cherche un stage PFE en cybersécurité", "find_jobs", "standard"),
    ("Y a-t-il des offres de stage à Casablanca ?", "find_jobs", "standard"),
    ("Montre-moi les stages en développement web", "find_jobs", "standard"),
    ("Quels outils je dois apprendre pour devenir data engineer ?", ("roadmap", "skills_gap"), "ambigu"),
    ("Qu'est-ce qui manque à mon CV pour un poste de développeur ?", "skills_gap", "standard"),
    ("Donne-moi un plan pour progresser en DevOps", "roadmap", "standard"),
    ("Que dois-je apprendre pour décrocher un stage en IA ?", "roadmap", "standard"),
    ("Quelles technologies me manquent pour les offres de data ?", "skills_gap", "standard"),
    ("Comment rédiger une lettre de motivation ?", "career_advice", "standard"),
    ("Comment me préparer à un entretien technique ?", "career_advice", "standard"),
    ("Quelle différence entre un stage PFE et un stage d'été ?", "career_advice", "standard"),
    ("Est-ce que je dois mettre mes projets académiques sur mon CV ?", ("career_advice", "analyze_cv"), "ambigu"),
    ("Quel métier choisir entre data engineer et data scientist ?", "career_advice", "standard"),
    ("Mon profil est-il adapté aux offres ?", ("find_jobs", "skills_gap"), "ambigu"),
    ("Quel temps fait-il demain ?", "other", "hors_sujet"),
    ("Raconte-moi une blague", "other", "hors_sujet"),
    ("Donne-moi une recette de couscous", "other", "hors_sujet"),
    ("Qui a gagné le match hier ?", "other", "hors_sujet"),
    ("Bonjour", "other", "hors_sujet"),
    ("Merci beaucoup", "other", "hors_sujet"),
    ("trouve moi un stge en data", "find_jobs", "fautes"),
    ("analyse mon cv stp", "analyze_cv", "fautes"),
    ("quelle competences il me manquent", "skills_gap", "fautes"),
    ("fais moi une roadmpa en cloud", "roadmap", "fautes"),
    ("cherche offres de stagge informatique", "find_jobs", "fautes"),
    ("bghit stage f data", "find_jobs", "darija"),
    ("wach kayn chi stage f l'informatique ?", "find_jobs", "darija"),
    ("chno khassni nt3elem bach nwelli data engineer ?", "roadmap", "darija"),
    ("chno homa l competences li nqsa lia ?", "skills_gap", "darija"),
    ("kifach ndir lettre de motivation ?", "career_advice", "darija"),
    ("wach l CV dyali mzyan ?", "analyze_cv", "darija"),
    ("Find me an internship in AI", "find_jobs", "anglais"),
    ("What skills am I missing for backend?", "skills_gap", "anglais"),
    ("Give me a learning roadmap for cloud", "roadmap", "anglais"),
]

# Jeu de test externe (ex. le jeu de 22 phrases jamais vues)
if len(sys.argv) > 1:
    SET = [tuple(x) for x in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))]
    OUT_NAME = "results_routing_holdout.json"
else:
    OUT_NAME = "results_routing.json"


def ok(pred, exp):
    return pred in (exp if isinstance(exp, (tuple, list)) else (exp,))


def pct(a, n):
    return f"{100 * a / n:.0f} % ({a}/{n})"


rows, llm_fail = [], 0
start = time.time()
for msg, exp, cat in SET:
    kw = keyword_fallback(msg)
    try:
        llm = _llm_intent(msg)
    except Exception:
        llm, llm_fail = None, llm_fail + 1
    rows.append({"message": msg, "expected": exp, "category": cat,
                 "keywords": kw, "llm": llm, "final": classify_intent(msg)})

n = len(rows)
print(f"\n{n} phrases, {time.time() - start:.0f} s\n")
print("Mots-clés seuls :", pct(sum(ok(r["keywords"], r["expected"]) for r in rows), n))
print("LLM seul        :", pct(sum(ok(r["llm"], r["expected"]) for r in rows), n))
print("Système complet :", pct(sum(ok(r["final"], r["expected"]) for r in rows), n))
print("Sorties structurées valides :", pct(n - llm_fail, n))

by_cat = defaultdict(list)
for r in rows:
    by_cat[r["category"]].append(ok(r["final"], r["expected"]))
print("\nSystème complet par catégorie :")
for cat, res in by_cat.items():
    print(f"  {cat:11s} {pct(sum(res), len(res))}")

print("\nErreurs du système complet :")
for r in rows:
    if not ok(r["final"], r["expected"]):
        print(f"  [{r['category']}] {r['message']}  attendu={r['expected']}  obtenu={r['final']}")

out_dir = Path("data/evaluation")
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / OUT_NAME).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")