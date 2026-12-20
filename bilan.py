"""Barème explicite pour les 14 scénarios. Le fichier JSON complet permet la relecture."""
import csv
import json
import re
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent/"resultats"
MODES = ["classique","documents","agent"]
GROUPES = {"PDF":["D1","D2","D3","D4"], "SQL ou Web":["S1","S2","W1","W2"],
           "Combinaisons":["DS","SW","DW","DSW"],"Refus":["N1","H1"]}


def noter(r):
    i,t = r["id"],r["reponse"].lower()
    if i in GROUPES["Refus"]:
        return int(not r["sources"] and any(m in t for m in
                    ["aucune note","ne trouve pas","mode pdf seul","je peux aider"])),1
    tests = []
    if i in ("D1","D4","DS"):
        tests.append("append" in t)
    if i in ("D2","DSW"):
        tests.append("**" in t)
    if i in ("D3","DW"):
        tests.append("%" in t)
    if i in ("S1","DS","SW","DSW"):
        attendu = {"SW":"18/20","DSW":"13/20"}.get(i,"15/20")
        tests.append(attendu in t)
    if i=="S2":
        tests.append(bool(re.search(r"nombre 2\b",t)))
    if i in ("W1","W2","SW","DW","DSW"):
        web = [x["observation"] for x in r["trace"] if x["action"]=="WEB"]
        if i=="W2":
            tests.append(any("numpy/numpy" in t and "https://github.com/numpy/numpy" in x["sources"] for x in web))
        else:
            nom = "requests" if i=="SW" else "numpy"
            tests.append(any(x.get("paquet")==nom and x.get("version") and x["version"] in t for x in web))
    return sum(tests),len(tests)


def bilan():
    lignes = json.loads((DOSSIER/"comparaison.json").read_text(encoding="utf8"))
    ids = sum(GROUPES.values(),[])
    assert len(lignes)==len(ids)*len(MODES)
    assert {(r["id"],r["mode"]) for r in lignes}=={(i,m) for i in ids for m in MODES}
    with (DOSSIER/"detail.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Test","Mode","Éléments obtenus","Attendus","Secondes","Entrée","Sortie","Appels","Réponse"])
        for r in lignes:
            ok,n = noter(r)
            w.writerow([r["id"],r["mode"],ok,n,r["secondes"],r["entree"],r["sortie"],r["appels"],r["reponse"]])
    resume = []
    for nom,tests in {**GROUPES,"Total":ids}.items():
        for mode in MODES:
            groupe = [r for r in lignes if r["id"] in tests and r["mode"]==mode]
            notes = [noter(r) for r in groupe]
            resume.append(dict(groupe=nom,mode=mode,n=len(groupe),complets=sum(a==b for a,b in notes),
               partiels=sum(0<a<b for a,b in notes),secondes=round(sum(r["secondes"] for r in groupe)/len(groupe),3),
               entree=sum(r["entree"] for r in groupe),sortie=sum(r["sortie"] for r in groupe),
               appels=sum(r["appels"] for r in groupe)))
    with (DOSSIER/"bilan.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(resume[0]))
        w.writeheader()
        w.writerows(resume)
    return resume


if __name__=="__main__":
    for r in bilan():
        print(r)
