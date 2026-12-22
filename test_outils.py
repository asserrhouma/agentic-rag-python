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

    def test_comparaison(self):
        r = rechercher_notes("Compare la moyenne de Lina et Sami sur les listes")
        self.assertEqual(r["lignes"], [{"prenom":"Lina","moyenne":15}, {"prenom":"Sami","moyenne":11}])
        self.assertEqual(r["parametres"], ["Lina","Sami","listes"])
        self.assertNotIn("Lina", r["sql"])

    def test_themes(self):
        r = rechercher_notes("Moyenne de Lina sur les listes et les exceptions")
        self.assertEqual(r["lignes"], [{"theme":"exceptions","moyenne":17},{"theme":"listes","moyenne":15}])

    def test_theme_absent(self):
        for theme in ("tuples", "boucles", "fonctions"):
            r = rechercher_notes("Moyenne de Lina sur les " + theme)
            self.assertFalse(r["lignes"])
            self.assertFalse(r["sources"])

    def test_ambiguite(self):
        r = rechercher_notes("Moyenne de Sami en calcul et de Lina sur les listes")
        self.assertTrue(r["precision"])
        self.assertFalse(r["sources"])

    def test_seuil_decimal(self):
        self.assertEqual(rechercher_notes("Combien de notes de moins de 10,5 ?")["lignes"], [{"nombre":5}])
        self.assertEqual(rechercher_notes("Combien de notes au plus 10 ?")["lignes"], [{"nombre":5}])

    def test_demande_sans_mesure(self):
        self.assertFalse(rechercher_notes("Comment déclarer une variable ?")["sources"])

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
