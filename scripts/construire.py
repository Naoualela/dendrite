"""Fabrique le site (dossier public/) à partir de config.json et de articles/*.json."""
import json
import os
import re
import shutil
import unicodedata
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


def adresse_page(nom):
    """« Naoual El Annas » devient « naoual-el-annas »."""
    sans_accents = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", sans_accents).strip("-")


def balises(adresse, titre, description, donnees=None):
    """Ce que lisent Google et les réseaux sociaux."""
    t, d, u = escape(titre), escape(description), escape(adresse)
    sortie = (f'<link rel="canonical" href="{u}">\n<meta property="og:title" content="{t}">\n'
              f'<meta property="og:description" content="{d}">\n<meta property="og:url" content="{u}">\n'
              '<meta property="og:locale" content="fr_FR">')
    if donnees:
        texte = json.dumps(donnees, ensure_ascii=False).replace("<", "\\u003c")
        sortie += f'\n<script type="application/ld+json">{texte}</script>'
    return sortie


def fiche_personne(config, adresse):
    p = config["praticien"]
    liens = [x for x in (lien_sur(p["reseau"]), lien_sur(config["liste_attente"]["lien"])) if x]
    return {"@context": "https://schema.org", "@type": "ProfilePage", "url": adresse, "mainEntity": {
        "@type": "Person", "name": p["nom"], "jobTitle": p["titre"], "url": adresse, "sameAs": liens,
        "workLocation": {"@type": "Place", "address": p["lieu"].replace("\n", ", ")}}}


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
    base = config["adresse_du_site"]
    dossier = adresse_page(config["praticien"]["nom"]) if praticien and not APERCU else ""
    if dossier:  # la présentation a sa propre adresse, que Google peut proposer
        lien_entete = lien_entete.replace("#cabinet", dossier + "/")
        bandeau = bandeau.replace("#cabinet", dossier + "/")
    titre = f"{config['nom']} : la recherche sur l'autisme, le TDAH et le neurodéveloppement"
    if APERCU:
        titre = config["nom"]
    modele = (RACINE / "modele" / "index.html").read_text("utf-8")
    valeurs = {
        "PAGE": "",
        "BASE": "",
        "TITRE_PAGE": escape(titre),
        "REFERENCEMENT": "" if APERCU else balises(base, titre, config["description"]),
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

    def remplir(v):
        texte = modele
        for cle, valeur in v.items():
            texte = texte.replace("{{" + cle + "}}", valeur)
        return texte

    public = RACINE / "public"
    shutil.rmtree(public, ignore_errors=True)
    shutil.copytree(RACINE / "modele" / "fonts", public / "fonts")
    for image in (config["praticien"]["photo"], config["praticien"]["logo_cabinet"]):
        if image:
            shutil.copy(RACINE / Path(image).name, public / Path(image).name)
    (public / "index.html").write_text(remplir(valeurs), "utf-8")
    adresses = [base]
    if dossier:
        p, url = config["praticien"], f"{base}{dossier}/"
        titre_p = f"{p['nom']}, psychologue à Grenoble" if "Grenoble" in p["lieu"] else f"{p['nom']}, {p['titre']}"
        resume = f"{p['nom']}, {p['titre'][:1].lower() + p['titre'][1:]}. {p['presentation'].splitlines()[0]}"
        page = remplir(valeurs | {
            "PAGE": "cabinet", "BASE": '<base href="../">\n', "TITRE_PAGE": escape(titre_p),
            "DESCRIPTION": escape(resume),
            "REFERENCEMENT": balises(url, titre_p, resume, fiche_personne(config, url)),
            "BANDEAU": "",
            "DONNEES": json.dumps({"themes": donnees["themes"], "articles": []}, ensure_ascii=False),
        })
        # Sur cette page, le titre principal est le nom de la personne.
        page = re.sub(r'<h1 class="nom">(.*?)</h1>', r'<div class="nom">\1</div>', page)
        nom = escape(p["nom"])
        page = page.replace(f"<h2>{nom}</h2>", f"<h1>{nom}</h1>")
        page = page.replace('id="p-cabinet" hidden', 'id="p-cabinet"').replace('id="liste"', 'id="liste" hidden')
        page = page.replace('class="tete" id="tete"', 'class="tete petit" id="tete"')
        (public / dossier).mkdir()
        (public / dossier / "index.html").write_text(page, "utf-8")
        adresses.append(url)
    plan = "".join(f"<url><loc>{escape(u)}</loc></url>" for u in adresses)
    (public / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{plan}</urlset>', "utf-8")
    for preuve in RACINE.glob("google*.html"):  # fichier de validation de Google Search Console
        shutil.copy(preuve, public / preuve.name)
    (public / "feed.xml").write_text(flux_rss(config, articles), "utf-8")
    print(f"Site construit : {len(articles)} articles visibles.")


if __name__ == "__main__":
    construire()
