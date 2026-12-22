"""Petits contre-exemples pour contrôler le barème."""
import unittest
from bilan import noter


class Bareme(unittest.TestCase):
    def test_gras(self):
        r = {"id":"DSW", "reponse":"**Puissance** et **NumPy**"}
        self.assertEqual(noter(r, {}), (0, 3))
        r["reponse"] = "[DOC] **\n[SQL] moyenne 13/20\n[WEB] numpy 2.5.5"
        self.assertEqual(noter(r, {"DSW":"2.5.5"}), (3, 3))

    def test_version(self):
        r = {"id":"W1", "reponse":"NumPy 2.5.51"}
        self.assertEqual(noter(r, {"W1":"2.5.5"}), (0, 1))
        r["reponse"] = "NumPy 2.5.5"
        self.assertEqual(noter(r, {"W1":"2.5.5"}), (1, 1))

    def test_refus(self):
        r = {"id":"H1", "reponse":"Aucune note", "sources":[]}
        self.assertEqual(noter(r, {}), (0, 1))


if __name__=="__main__":
    unittest.main(verbosity=2)
