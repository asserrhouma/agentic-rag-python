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


def criteres(question):
    q = normaliser(question)
    noms = [r["prenom"] for r in lire("SELECT prenom FROM etudiants", [])]
    nom = next((n for n in noms if re.search(r"\b"+normaliser(n)+r"\b", q)), "")
    inconnu = re.search(r"\b(?:moyenne|notes?|score|resultats?) (?:de |d['’])([a-z]+)", q)
    if not nom and inconnu and inconnu[1] not in ("la","l","tous","toutes","chaque","nos","classe","mes","moins","plus","plusieurs","calcul","listes","python"):
        nom = inconnu[1].title()
    themes = {"listes":r"\blistes?\b", "calcul":r"\b(calculs?|puissances?|division|modulo)\b",
              "exceptions":r"\b(exceptions?|erreurs?|finally)\b"}
    theme = next((t for t, motif in themes.items() if re.search(motif,q)), "")
    if "dictionnaire" in q:
        theme = "dictionnaires"  # Thème étudié dans le PDF, sans note dans cette base.
    return nom, theme


def rechercher_notes(question):
    q = normaliser(question)
    nom, theme = criteres(question)
    filtres, params = [], []
    for valeur, col in [(nom,"e.prenom"),(theme,"x.theme")]:
        if valeur:
            filtres.append(col+" = ?")
            params.append(valeur)
    seuil = re.search(r"(moins de|plus de|au moins|inferieures? a|superieures? a) (\d+)", q)
    if seuil:
        op = ">=" if seuil[1]=="au moins" else ("<" if seuil[1].startswith(("moins","inf")) else ">")
        filtres.append(f"n.note {op} ?")
        params.append(int(seuil[2]))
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
    elif re.search(r"(par|chaque) (etudiant|eleve|personne)",q):
        groupe = ["e.prenom"]
    elif re.search(r"(par|chaque) (theme|chapitre)",q):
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
    scope = " · ".join(v for v in [nom, theme, seuil[0] if seuil else ""] if v)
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
