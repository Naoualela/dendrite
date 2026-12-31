"""Fabrique le site (dossier public/) à partir de config.json et de articles/*.json."""
import json
import os
import shutil
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def charger_articles():
    articles = [json.loads(f.read_text("utf-8")) for f in (RACINE / "articles").glob("*.json")]
    visibles = [a for a in articles if a["statut"] in ("relu", "non_relu")]
    return sorted(visibles, key=lambda a: (a["publie_le"], a.get("ordre", 0)), reverse=True)


def flux_rss(config, articles):
    base = config["adresse_du_site"]
    entrees = []
    for a in articles[:40]:
        date = datetime.fromisoformat(a["publie_le"]).replace(tzinfo=timezone.utc)
        mention = "Relu" if a["statut"] == "relu" else "Non relu"
        lien = f"{base}#a-{a['id']}"
        entrees.append(
            f"<item><title>{escape(a['titre'])}</title><link>{escape(lien)}</link>"
            f"<guid>{escape(lien)}</guid><pubDate>{format_datetime(date)}</pubDate>"
            f"<description>{escape('[' + mention + '] ' + a['accroche_clair'])}</description></item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        f"<title>{escape(config['nom'])}</title><link>{escape(base)}</link>"
        f"<description>{escape(config['slogan'])}</description><language>fr</language>"
        + "".join(entrees) + "</channel></rss>"
    )


APERCU = os.environ.get("APERCU") == "1"  # montre les champs vides, pour la maquette


def lien_sur(adresse):
    return adresse if adresse.startswith("https://") else ""


def champ(valeur, attendu, balise="p"):
    """Le texte saisi ; s'il est vide, rien en ligne, ou un repère « À compléter » dans la maquette."""
    if isinstance(valeur, list):
        if valeur:
            return "<ul>" + "".join(f"<li>{escape(v)}</li>" for v in valeur) + "</ul>"
    elif valeur:
        return "".join(f"<{balise}>{escape(bloc)}</{balise}>" for bloc in valeur.split("\n") if bloc.strip())
    return f'<{balise} class="blanc">À compléter : {escape(attendu)}</{balise}>' if APERCU else ""


def rubrique(titre, contenu):
    return f"<h3>{titre}</h3>{contenu}" if contenu else ""


def bloc_attente(liste):
    urgence = ("<p>Cette liste ne convient pas à une urgence. En cas de danger immédiat, appelez le 15 ou le 112. "
               "En cas d'idées suicidaires, le 3114 répond jour et nuit, gratuitement.</p>")
    if not liste["ouverte"]:
        return "<h3>Liste d'attente</h3><p>Les inscriptions sont fermées pour le moment.</p>" + urgence
    lien = lien_sur(liste["lien"])
    if lien:
        bouton = f'<a class="bouton" href="{escape(lien)}" rel="noopener">M\'inscrire sur la liste d\'attente</a>'
    elif APERCU:
        bouton = ('<span class="bouton inactif">M\'inscrire sur la liste d\'attente</span>'
                  '<p class="blanc">À compléter : le lien vers votre formulaire</p>')
    else:
        return ""
    delai = champ(liste["delai"], "le délai moyen avant un premier rendez-vous")
    return f"<h3>Liste d'attente</h3>{delai}{champ(liste['consigne'], 'la consigne')}{bouton}{urgence}"


def page_praticien(config):
    """Renvoie (page de présentation, lien d'en-tête, bandeau d'accueil)."""
    p = config["praticien"]
    if not (APERCU or (p["afficher"] and p["nom"])):
        return "", "", ""
    photo = ""
    if p["photo"]:
        photo = f'<img src="{escape(p["photo"])}" alt="Portrait de {escape(p["nom"])}">'
    logo = f'<img class="logo" src="{escape(p["logo_cabinet"])}" alt="Logo du cabinet">' if p["logo_cabinet"] else ""
    reseau = lien_sur(p["reseau"])
    pratique = (
        rubrique("Langues parlées", champ(p["langues"], "les langues dans lesquelles vous recevez"))
        + rubrique("Où et comment", champ(p["lieu"], "ville, adresse, visioconférence ou non") + logo)
        + rubrique("Tarifs", champ(p["tarifs"], "") if p["tarifs"] else "")
        + rubrique("Numéro professionnel", champ(p["numero_professionnel"], "votre numéro d'enregistrement de psychologue"))
        + (f'<p><a href="{escape(reseau)}">Me suivre sur LinkedIn</a></p>' if reseau else "")
    )
    page = f"""<section class="large article cabinet" id="p-cabinet" hidden>
<div class="qui{"" if photo else " sans-photo"}">{photo}<div>{champ(p["nom"], "votre nom", "h2")}<p class="role">{escape(p["titre"])}</p>{champ(p["presentation"], "trois ou quatre phrases sur vous, votre approche et pourquoi ce site")}</div></div>
<div class="corps"><div class="txt">{rubrique("Pour qui", champ(p["pour_qui"], "âges et situations que vous recevez"))}{rubrique("Ce que je propose", champ(p["accompagnements"], "bilans, accompagnements, guidance parentale, formations"))}{rubrique("Parcours", champ(p["parcours"], "diplômes et expériences"))}{pratique}</div>
<aside class="attente">{bloc_attente(config["liste_attente"])}</aside></div></section>"""
    nom = escape(p["nom"]) or "votre nom"
    bandeau = f"""<aside class="tenu"><p>Ce site est tenu par <b>{nom}</b>, {escape(p["titre"][:1].lower() + p["titre"][1:])}.</p><a class="bouton" href="#cabinet">Présentation et liste d'attente</a></aside>"""
    return page, '<a class="moi" href="#cabinet">Qui suis-je</a>', bandeau


def construire():
    config = json.loads((RACINE / "config.json").read_text("utf-8"))
    depot = os.environ.get("GITHUB_REPOSITORY", "")
    if "VOTRE-COMPTE" in config["adresse_du_site"] and "/" in depot:  # adresse déduite du dépôt GitHub
        compte, nom = depot.split("/", 1)
        config["adresse_du_site"] = f"https://{compte.lower()}.github.io/" + ("" if nom.lower() == f"{compte.lower()}.github.io" else f"{nom}/")
    articles = charger_articles()
    donnees = {
        "themes": [{"id": t["id"], "nom": t["nom"]} for t in config["themes"]],
        "articles": articles,
    }
    praticien, lien_entete, bandeau = page_praticien(config)
    page = (RACINE / "modele" / "index.html").read_text("utf-8")
    valeurs = {
        "NOM": escape(config["nom"]),
        "SLOGAN": escape(config["slogan"]),
        "DESCRIPTION": escape(config["description"]),
        "EDITEUR": escape(config["editeur"] or "à compléter"),
        "CONTACT": escape(config["contact"] or "à compléter"),
        "PRATICIEN": praticien,
        "LIEN_PRATICIEN": lien_entete,
        "BANDEAU": bandeau,
        "ARBRE": (RACINE / "modele" / "arbre.svg").read_text("utf-8"),
        # « < » est échappé pour qu'un texte ne puisse jamais fermer la balise script.
        "DONNEES": json.dumps(donnees, ensure_ascii=False).replace("<", "\\u003c"),
    }
    for cle, valeur in valeurs.items():
        page = page.replace("{{" + cle + "}}", valeur)
    public = RACINE / "public"
    shutil.rmtree(public, ignore_errors=True)
    shutil.copytree(RACINE / "modele" / "fonts", public / "fonts")
    for image in (config["praticien"]["photo"], config["praticien"]["logo_cabinet"]):
        if image:
            shutil.copy(RACINE / Path(image).name, public / Path(image).name)
    (public / "index.html").write_text(page, "utf-8")
    (public / "feed.xml").write_text(flux_rss(config, articles), "utf-8")
    print(f"Site construit : {len(articles)} articles visibles.")


if __name__ == "__main__":
    construire()
