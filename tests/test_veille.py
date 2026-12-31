"""Tests sans connexion : PubMed et Claude sont remplacés par des réponses factices (études inventées)."""
import copy
import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import veille

CONFIG = json.loads((veille.RACINE / "config.json").read_text("utf-8"))


def xml(pmid, titre, types=("Journal Article",), revue="Autism", resume=None):
    resume = resume or ("We ran a randomized trial with 1,655 autistic children aged five to 16 years. "
                        "The effect was g = 0.61 (95% CI .45-.76). Twenty-eight schools took part. " + "Text. " * 80)
    return f"""<PubmedArticle><MedlineCitation><PMID>{pmid}</PMID><Article><Journal><JournalIssue><PubDate>
    <Year>2026</Year></PubDate></JournalIssue><Title>{revue}</Title></Journal><ArticleTitle>{titre}</ArticleTitle>
    <Abstract><AbstractText Label="METHODS">{resume}</AbstractText></Abstract><AuthorList><Author><LastName>Test</LastName>
    <Initials>A</Initials></Author></AuthorList><PublicationTypeList>{''.join(f'<PublicationType>{t}</PublicationType>' for t in types)}
    </PublicationTypeList></Article><MedlineJournalInfo><MedlineTA>{revue}</MedlineTA></MedlineJournalInfo></MedlineCitation>
    <PubmedData><ArticleIdList><ArticleId IdType="doi">10.1/x</ArticleId></ArticleIdList></PubmedData></PubmedArticle>"""


def notices(*x):
    return veille.lire_notices("<PubmedArticleSet>" + "".join(x) + "</PubmedArticleSet>")


BON = {
    "titre": "Un essai chez des enfants autistes", "accroche_clair": "Un progrès moyen.", "accroche_critique": "g = 0,61.",
    "type_etude": "Essai randomisé", "participants": "1 655 enfants de 5 à 16 ans, 28 écoles",
    "clair": {"resultat": "a", "concretement": "b", "prudence": "c"},
    "critique": {"question": "q", "methode": "m", "resultats": "g = 0,61 (IC 95 % 0,45 à 0,76)", "points_forts": [], "limites": [], "pratique": "p"},
    "conflits": "Non précisé", "effets": {"mesure": "g", "lecture": "l", "lignes": [{"nom": "x", "valeur": .61, "bas": .45, "haut": .76}]},
}


def test_lecture_et_effectif():
    n = notices(xml(1, "An autism trial"))[0]
    assert (n["pmid"], n["doi"], n["annee"], n["revue"]) == ("1", "10.1/x", "2026", "Autism")
    assert veille.effectif(n["resume"]) == 1655


def test_exclusions():
    for titre, types in [("Autism trial: a study protocol", ()), ("Autism in mice", ()), ("Autism", ("Retracted Publication",)), ("Autism", ("Editorial",))]:
        assert veille.noter(notices(xml(1, titre, types))[0], []) is None


def test_calendrier():
    from datetime import date
    semaine = [veille.theme_du_jour(CONFIG, date(2027, 1, 4 + i)) for i in range(7)]  # le 4 janvier est un lundi
    assert [t and t["id"] for t in semaine] == ["tsa", "tdah", "langage", "tdi", "tics", None, None]
    assert veille.theme_du_jour(CONFIG, date(2027, 1, 9), "Tics et Tourette")["id"] == "tics"


def test_un_article_du_trouble_du_jour():
    x = [xml(i, "Autism: a meta-analysis") for i in range(1, 6)] + [xml(9, "Tourette and autism: a randomized trial", revue="Mov Disord")]
    tics = veille.theme_du_jour(CONFIG, None, "Tics et Tourette")
    choix = veille.selectionner(notices(*x), CONFIG, tics)
    assert [(n["pmid"], n["themes"]) for n in choix] == [("9", ["tics", "tsa"])]
    assert veille.selectionner(notices(*x[:5]), CONFIG, tics) == []


def test_un_bon_texte_passe():
    assert veille.controler(BON, notices(xml(1, "An autism trial"))[0]) == []


def test_erreurs_bloquees():
    n = notices(xml(1, "An autism trial"))[0]
    for champ, valeur, attendu in [("participants", "1 700 enfants", "1700"), ("accroche_clair", "Ils souffrent d'autisme", "Formulation"),
                                   ("accroche_clair", "des personnes atteintes d’autisme", "Formulation")]:
        a = copy.deepcopy(BON); a[champ] = valeur
        assert attendu in " ".join(veille.controler(a, n))
    a = copy.deepcopy(BON); a["effets"]["lignes"][0]["valeur"] = .76; a["effets"]["lignes"][0]["haut"] = .61
    assert "incohérent" in " ".join(veille.controler(a, n))


def test_cause_dans_une_etude_observationnelle():
    n = notices(xml(1, "Screens and autism", resume="A cohort of 1,655 children aged 5 to 16, 28 schools, 0.61 .45 .76. " + "Text. " * 100))[0]
    a = copy.deepcopy(BON); a["titre"] = "Les écrans provoquent des retards"
    assert "verbe de cause" in " ".join(veille.controler(a, n))


def faux_client(*textes):
    file = list(textes)
    def create(**k):
        create.appels.append(k)
        return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=json.dumps(file.pop(0)))])
    create.appels = []
    return SimpleNamespace(messages=SimpleNamespace(create=create))


def test_reprise_puis_publication():
    faux = copy.deepcopy(BON); faux["participants"] = "999 enfants"
    n = notices(xml(1, "An autism trial"))[0] | {"themes": ["tsa"], "note": 9}
    c = faux_client(faux, BON)
    a = veille.traiter(c, CONFIG, n)
    assert a["statut"] == "non_relu" and len(c.messages.create.appels) == 2
    assert "999" in c.messages.create.appels[1]["messages"][0]["content"]
    assert veille.traiter(faux_client(faux, faux), CONFIG, n) is None


def test_sujet_sensible_mis_en_attente():
    n = notices(xml(1, "Risperidone in autism: a randomized trial"))[0] | {"themes": ["tsa"], "note": 9}
    assert veille.traiter(faux_client(BON), CONFIG, n)["statut"] == "en_attente"


def test_page_praticien():
    import construire
    c = copy.deepcopy(CONFIG)
    c["praticien"]["afficher"] = False
    assert construire.page_praticien(c) == ("", "", "")  # masquée tant qu'elle n'est pas remplie
    c["praticien"] |= {"afficher": True, "nom": "Nom <Test>"}
    c["liste_attente"]["lien"] = "https://exemple.fr/liste"
    page = construire.page_praticien(c)[0]
    assert "Nom &lt;Test&gt;" in page and "https://exemple.fr/liste" in page and "À compléter" not in page
    c["liste_attente"]["lien"] = "javascript:alert(1)"
    assert "javascript" not in construire.page_praticien(c)[0]
    c["liste_attente"]["ouverte"] = False
    assert "fermées" in construire.page_praticien(c)[0]
