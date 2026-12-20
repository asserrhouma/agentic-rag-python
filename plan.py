"""Le modèle choisit un itinéraire sous contrainte de vocabulaire."""
import re

REGLES = """Route each request to a tool. Output only the correct tool name. Use Python for Python programming questions, Grades for students' scores, Web for package versions or GitHub, Other for unrelated topics.
Comment utiliser une boucle ? Python
A quoi sert range ? Python
Quelle est la moyenne de Ali ? Grades
Version de pandas sur PyPI ? Web
Combien coûte un taxi ? Other"""


def segments(question):
    # Séparer les demandes indépendantes, garder les « et » à l'intérieur d'un sujet.
    parties = re.split(r"\s*(?:[;,?]|\bet\b)\s*(?=(?:quelle?s?|comment|combien|donne|cherche|affiche|explique|(?:la )?moyenne|(?:la )?version|les notes|que fait)\b)", question,flags=re.I)
    return [p.strip(" ,;?")+" ?" for p in parties if p.strip(" ,;?")][:4]


def classer(llm, question):
    from llama_cpp import LlamaGrammar
    grammaire = LlamaGrammar.from_string('root ::= "Python" | "Grades" | "Web" | "Other"',verbose=False)
    choix = llm.create_chat_completion(messages=[{"role":"system","content":REGLES},
             {"role":"user","content":question}], grammar=grammaire, max_tokens=8, temperature=0, seed=42)
    return {"Python":"DOC","Grades":"SQL","Web":"WEB","Other":"HORS"}[choix["choices"][0]["message"]["content"].strip()]


def proposer(llm, question):
    plan = {}
    for partie in segments(question):
        outil = classer(llm, partie)
        if outil in plan:
            plan[outil] += " et " + partie
        else:
            plan[outil] = partie
    return plan
