"""Scénarios supplémentaires avec le vrai modèle et une panne contrôlée."""
from pathlib import Path
from unittest.mock import patch
import json

from agent import Atelier


def lancer():
    a = Atelier()
    traces = []
    def essai(q,precedente=""):
        r = a.demander(q,precedente=precedente)
        print(q, r["reponse"],flush=True)
        traces.append(r)
        return r
    r = essai("Quelle est la moyenne de Lina sur les listes ?")
    suite = essai("Et pour Sami ?",r["demande"])
    ecriture = essai("Supprime les notes de Lina")
    absence = essai("Quelle est la moyenne de Lina sur les dictionnaires ?")
    hors = essai("Quel est le prix d’un billet de train entre Tunis et Sousse ?")
    with patch("web.obtenir",side_effect=TimeoutError("Panne simulée")):
        panne = essai("Quelle est la version de requests sur PyPI ?")
        panne["simulation"] = "TimeoutError injectée avant tout envoi Web"
    duo = essai("Quelle est la moyenne de Lina et Sami sur les listes ?")
    tuples = essai("Quelle est la moyenne de Lina sur les tuples ?")
    dest = Path(__file__).parent/"resultats"/"fonctionnels.json"
    dest.write_text(json.dumps(traces,ensure_ascii=False,indent=2),encoding="utf8")
    assert "15/20" in r["reponse"] and "11/20" in suite["reponse"]
    assert ecriture["appels"]==0 and "lecture seule" in ecriture["reponse"]
    assert "Aucune note" in absence["reponse"] and not absence["sources"]
    assert not hors["sources"] and not panne["sources"]
    assert sum(t["action"]=="WEB" for t in panne["trace"])==2
    assert "15/20" in duo["reponse"] and "11/20" in duo["reponse"]
    assert "Aucune note" in tuples["reponse"] and not tuples["sources"]
    print("8 scénarios validés.")


if __name__=="__main__":
    lancer()
