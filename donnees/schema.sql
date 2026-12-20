PRAGMA foreign_keys = ON;
BEGIN;
DROP TABLE IF EXISTS notes;
DROP TABLE IF EXISTS exercices;
DROP TABLE IF EXISTS etudiants;

CREATE TABLE etudiants (
  id INTEGER PRIMARY KEY,
  prenom TEXT UNIQUE NOT NULL
);
CREATE TABLE exercices (
  id INTEGER PRIMARY KEY,
  theme TEXT NOT NULL,
  titre TEXT NOT NULL
);
CREATE TABLE notes (
  etudiant_id INTEGER REFERENCES etudiants(id) NOT NULL,
  exercice_id INTEGER REFERENCES exercices(id) NOT NULL,
  note INTEGER NOT NULL CHECK(note BETWEEN 0 AND 20),
  PRIMARY KEY(etudiant_id, exercice_id)
);

-- Jeu de démonstration fictif. Une note par étudiant et par exercice.
INSERT INTO etudiants VALUES (1,'Lina'),(2,'Sami'),(3,'Ines'),(4,'Yassine');
INSERT INTO exercices VALUES
(1,'listes','Ajouter un élément'),(2,'listes','Vider une liste'),
(3,'calcul','Calculer une puissance'),(4,'calcul','Reste de la division'),
(5,'exceptions','Intercepter une erreur'),(6,'exceptions','Bloc finally');
INSERT INTO notes VALUES
(1,1,16),(1,2,14),(1,3,12),(1,4,14),(1,5,18),(1,6,16),
(2,1,10),(2,2,12),(2,3,18),(2,4,18),(2,5,9),(2,6,11),
(3,1,19),(3,2,17),(3,3,16),(3,4,14),(3,5,13),(3,6,15),
(4,1,8),(4,2,10),(4,3,10),(4,4,12),(4,5,16),(4,6,14);
COMMIT;
