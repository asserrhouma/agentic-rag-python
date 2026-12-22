"""Même corpus, même modèle, mêmes questions. Un seul processus et pas d'historique."""
import json
from pathlib import Path
from agent import Atelier

RACINE = Path(__file__).resolve().parent
QUESTIONS = json.loads((RACINE/"questions.json").read_text(encoding="utf8"))
MODES = ["classique","documents","agent"]


def lancer():
    a = Atelier()
    a.demander("À quoi sert une liste en Python ?", "classique")
    resultats = []
    dest = RACINE/"resultats"/"comparaison.json"
    dest.parent.mkdir(exist_ok=True)
    temp = dest.with_suffix(".part")
    for i,(identifiant,question,attendu) in enumerate(QUESTIONS):
        for mode in MODES[i%3:]+MODES[:i%3]:
            r = a.demander(question,mode)
            resultats.append(dict(id=identifiant,attendu=attendu,**r))
            print(identifiant, mode, r["reponse"][:170], r["appels"],r["secondes"],flush=True)
            temp.write_text(json.dumps(resultats,indent=2,ensure_ascii=False),encoding="utf8")
    temp.replace(dest)


if __name__=="__main__":
    lancer()
