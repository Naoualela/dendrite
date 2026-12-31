"""Change le statut d'un article : relu, retiré ou remis en « non relu ».

Lancé par le bouton « Run workflow » de GitHub. Valeurs lues dans ACTION, ARTICLE et NOTE.
"""
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

ARTICLES = Path(__file__).resolve().parent.parent / "articles"
STATUTS = {"Marquer comme relu": "relu", "Retirer du site": "retire", "Remettre en non relu": "non_relu"}


def changer(action, identifiant, note):
    if action not in STATUTS:
        sys.exit(f"Action inconnue : {action}")
    if not re.fullmatch(r"[A-Za-z0-9]+", identifiant):
        sys.exit("Indiquez le numéro de l'article, par exemple 42940735.")
    fichier = ARTICLES / f"{identifiant}.json"
    if not fichier.exists():
        sys.exit(f"Aucun article ne porte le numéro {identifiant}.")
    article = json.loads(fichier.read_text("utf-8"))
    article["statut"] = STATUTS[action]
    article["relu_le"] = date.today().isoformat() if article["statut"] == "relu" else ""
    if note:
        article["note_relecteur"] = note
    fichier.write_text(json.dumps(article, ensure_ascii=False, indent=2), "utf-8")
    print(f"{article['titre']} : {article['statut']}")


if __name__ == "__main__":
    changer(os.environ["ACTION"], os.environ.get("ARTICLE", "").strip(), os.environ.get("NOTE", "").strip())
