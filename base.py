"""Traduction du vocabulaire de l'atelier en requêtes SQLite paramétrées."""
import re
import sqlite3
import unicodedata
from contextlib import closing
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent / "donnees"
BASE = DOSSIER / "atelier.sqlite"


def creer():
    with closing(sqlite3.connect(BASE)) as db:
        db.executescript((DOSSIER / "schema.sql").read_text(encoding="utf8"))
        assert not db.execute("PRAGMA foreign_key_check").fetchall()


def normaliser(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte.lower())
                   if not unicodedata.combining(c))


def lire(sql, params):
    # Double protection. Aucune requête brute ne vient du navigateur.
    with closing(sqlite3.connect(BASE.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.row_factory = sqlite3.Row
        autorises = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
        db.set_authorizer(lambda op, *args: sqlite3.SQLITE_OK if op in autorises else sqlite3.SQLITE_DENY)
        return [dict(r) for r in db.execute(sql, params).fetchmany(30)]


THEMES = {
    "listes": r"\blistes?\b",
    "calcul": r"\b(calculs?|puissances?|division|modulo)\b",
    "exceptions": r"\b(exceptions?|erreurs?|finally)\b",
}


def filtres_question(question):
    """Repérer les noms et les thèmes sans perdre le deuxième critère."""
    q = normaliser(question)
    personnes = lire("SELECT prenom FROM etudiants ORDER BY id", [])
    noms = [r["prenom"] for r in personnes
            if re.search(r"\b" + re.escape(normaliser(r["prenom"])) + r"\b", q)]
    themes = [t for t, motif in THEMES.items() if re.search(motif, q)]
    # Ne pas renvoyer la moyenne de la classe pour un prénom absent.
    cible = re.search(r"\b(?:moyennes?|notes?|score|resultats?) (?:de |pour |d['’])([a-z-]+)", q)
    if not cible:
        cible = re.search(r"^et (?:pour )?([a-z-]+)", q)
    if cible and cible[1] not in ("la","le","les","l","tous","toutes","chaque","nos","classe",
                                 "mes","moins","plus","plusieurs","calcul","listes","python","en","sur","par"):
        if cible[1].title() not in noms and not any(re.fullmatch(m, cible[1]) for m in THEMES.values()):
            noms.append(cible[1].title())
    # Un thème absent doit garder un filtre, même après reformulation.
    for match in re.finditer(r"\b(?:sur|en|pour|concernant) (?:(?:les?|la|des|du) |l['’])?([a-z-]+)", q):
        mot = match[1]
        if mot.title() in noms or mot in {"classe","general","moyenne","tout","chaque","tous","toutes","python","atelier","theme","chapitre"}:
            continue
        if not any(re.fullmatch(m, mot) for m in THEMES.values()) and mot not in themes:
            themes.append(mot)
    return noms, themes


def criteres(question):
    noms, themes = filtres_question(question)
    return " et ".join(noms), " et ".join(themes)


def precision(message):
    return dict(texte="", lignes=[], sources=[], erreur=message, precision=True)


def rechercher_notes(question):
    q = normaliser(question)
    noms, themes = filtres_question(question)
    if not re.search(r"\b(moyennes?|notes?|scores?|resultats?|minimum|maximum)\b", q):
        return precision("Précise la note ou la moyenne recherchée.")
    if any(t not in THEMES for t in themes) and len(themes) > 1:
        return precision("Les thèmes disponibles sont les listes, le calcul et les exceptions.")
    if len(noms) > 1 and len(themes) > 1:
        return precision("Pour comparer plusieurs élèves, indique un seul thème à la fois.")
    if len(noms) > 1 and any(not lire("SELECT id FROM etudiants WHERE prenom = ?", [n]) for n in noms):
        return precision("Un prénom est absent de l’atelier. Vérifie les prénoms.")
    filtres, params = [], []
    for valeurs, col in [(noms, "e.prenom"), (themes, "x.theme")]:
        if valeurs:
            marqueurs = ", ".join("?" for _ in valeurs)
            filtres.append(col + (" = ?" if len(valeurs) == 1 else f" IN ({marqueurs})"))
            params.extend(valeurs)
    seuil = re.search(r"(moins de|plus de|au moins|au plus|inferieures? a|superieures? a) (\d+(?:[.,]\d+)?)", q)
    if seuil:
        op = {"au moins": ">=", "au plus": "<="}.get(seuil[1], "<" if seuil[1].startswith(("moins","inf")) else ">")
        valeur = float(seuil[2].replace(",", "."))
        if not 0 <= valeur <= 20:
            return precision("Le seuil doit être compris entre 0 et 20.")
        filtres.append(f"n.note {op} ?")
        params.append(int(valeur) if valeur.is_integer() else valeur)
    mesure = "moyenne"
    for cle, motif in [("nombre",r"combien|nombre"),("maximum",r"maxim|meilleure|plus haute"),
                       ("minimum",r"minim|plus basse|pire"),("moyenne",r"moyenne"),
                       ("note",r"detail|notes?|resultats?")]:
        if re.search(motif,q):
            mesure = cle
            break
    expr = {"moyenne":"ROUND(AVG(n.note),2)", "nombre":"COUNT(*)", "maximum":"MAX(n.note)",
            "minimum":"MIN(n.note)", "note":"n.note"}[mesure]
    groupe = []
    if mesure == "note":
        groupe = ["e.prenom","x.titre"]
    elif len(noms) > 1 or re.search(r"(par|chaque) (etudiant|eleve|personne)",q):
        groupe = ["e.prenom"]
    elif len(themes) > 1 or re.search(r"(par|chaque) (theme|chapitre)",q):
        groupe = ["x.theme"]
    sql = "SELECT " + ", ".join(groupe + [expr+" AS "+mesure])
    sql += " FROM notes n JOIN etudiants e ON e.id=n.etudiant_id JOIN exercices x ON x.id=n.exercice_id"
    if filtres:
        sql += " WHERE " + " AND ".join(filtres)
    if groupe:
        if mesure != "note":
            sql += " GROUP BY "+",".join(groupe)
        sql += " ORDER BY "+",".join(groupe)
    sql += " LIMIT 30"
    lignes = lire(sql, params)
    if not lignes or lignes[0][mesure] is None:
        lignes = []
    scope = " · ".join(v for v in [noms[0] if len(noms)==1 else "", themes[0] if len(themes)==1 else "", seuil[0] if seuil else ""] if v)
    faits = []
    for l in lignes:
        prefixe = " · ".join([str(v) for k,v in l.items() if k != mesure]+[mesure])
        valeur = str(l[mesure]).removesuffix(".0").replace(".",",")
        faits.append(f"{prefixe} {valeur}" + ("" if mesure=="nombre" else "/20"))
    return dict(texte=(scope+" — " if scope and faits else "")+"\n".join(faits),
                sql=sql, parametres=params, lignes=lignes, sources=["atelier.sqlite · notes, exercices, etudiants"] if faits else [])


if __name__ == "__main__":
    creer()
    print("Base créée dans", BASE)
