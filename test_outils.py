"""Tests locaux de la base et du service Web, sans télécharger le modèle."""
import sqlite3
import unittest
from unittest.mock import patch

from base import lire, rechercher_notes
from web import web


class Outils(unittest.TestCase):
    def test_moyenne(self):
        r = rechercher_notes("Moyenne de Lina sur les listes")
        self.assertEqual(r["lignes"],[{"moyenne":15}])
        self.assertEqual(r["parametres"],["Lina","listes"])
        self.assertEqual(r["sql"].count("JOIN"),2)

    def test_seuil(self):
        self.assertEqual(rechercher_notes("Combien de notes de moins de 10 dans la classe ?")["lignes"],[{"nombre":2}])

    def test_groupes(self):
        self.assertEqual(len(rechercher_notes("Moyenne par étudiant")["lignes"]),4)
        self.assertEqual(len(rechercher_notes("Moyenne par thème")["lignes"]),3)

    def test_absence(self):
        self.assertFalse(rechercher_notes("Moyenne de Nadia")["lignes"])
        self.assertFalse(rechercher_notes("Moyenne de Lina sur les dictionnaires")["lignes"])

    def test_ecriture_interdite(self):
        with self.assertRaises(sqlite3.DatabaseError):
            lire("DELETE FROM notes WHERE 1=0",[])
        self.assertEqual(lire("SELECT COUNT(*) AS n FROM notes",[])[0]["n"],24)

    @patch("web.obtenir",return_value={"info":{"version":"1.2.3"}})
    def test_web_simule(self, appel):
        self.assertEqual(web("Version de requests sur PyPI")["version"],"1.2.3")
        appel.assert_called_once_with("https://pypi.org/pypi/requests/json")


if __name__=="__main__":
    unittest.main(verbosity=2)
