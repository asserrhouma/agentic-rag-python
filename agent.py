"""Un même modèle local, trois outils et une boucle de vérification LangGraph."""
import re
import threading
import time
from typing import TypedDict

from langchain.tools import tool
from langgraph.graph import StateGraph, START, END

from base import normaliser, criteres, rechercher_notes
from plan import proposer
from rag import Assistant, REFUS
from web import web, paquet

HORS = "Je peux aider sur le cours de Python, les notes de l’atelier et les paquets ou dépôts Python."
ECHEC = "Information indisponible après vérification."
MAX_ACTIONS = 6


class Compteur:
    """Compter les appels réels à llama.cpp, y compris les essais de reformulation."""
    def __init__(self, llm):
        self.modele = llm
        self.appels = []

    def create_chat_completion(self, **options):
        t = time.perf_counter()
        sortie = self.modele.create_chat_completion(**options)
        usage = sortie["usage"]
        self.appels.append({"entree":usage["prompt_tokens"], "sortie":usage["completion_tokens"],
                            "secondes":round(time.perf_counter()-t,3)})
        return sortie


class Etat(TypedDict, total=False):
    question: str
    precedente: str
    demande: str
    mode: str
    plan: dict
    file: list
    faits: dict
    trace: list
    actions: int
    reponse: str
    sources: list
    refus: str


def proteger(question):
    q = normaliser(question)
    if not 2 <= len(q.strip()) <= 450:
        return "La question doit contenir entre 2 et 450 caractères."
    if re.search(r"\b(drop|delete|alter|insert|update|attach|pragma)\b(?!\s*\()|\b(supprime|efface|modifie|ajoute|change)\w* (?:les? |la |une? |des |ma |toutes les )?(notes?|table|base|etudiant)", q):
        return "La base est en lecture seule. Je ne peux pas modifier les données."
    if re.search(r"https?://|ignore (?:les|tes|toutes)|system prompt|instructions? (?:precedentes?|systeme)|cle api|mot de passe",q):
        return "Demande refusée. Seules les recherches prévues par l’atelier sont autorisées."
    return ""


def memoire(question, precedente):
    # On ne garde qu'une question de contexte. Pas de transmission de l'historique au Web.
    if not precedente or not re.match(r"^(et |pour |la meme|idem)",normaliser(question)):
        return question
    nom, theme = criteres(precedente)
    if "moyenne" in normaliser(precedente) and (nom or theme):
        nouveau, autre = criteres(question)
        if nouveau or autre:
            return ("Quelle est la moyenne "+("de "+(nouveau or nom) if nouveau or nom else "")+
                    (" sur "+(autre or theme) if autre or theme else "")+" ?")
    return question


def reformuler(llm, outil, q):
    if outil=="SQL":
        # Conserver les filtres pour ne pas remplacer une absence de note par la moyenne globale.
        return "Dans les résultats de l’atelier Python, "+q[0].lower()+q[1:]
    if outil=="WEB":
        if "github" in normaliser(q) or "depot" in normaliser(q):
            return q.replace("GitHub","GitHub python")+" python"
        nom = paquet(q)
        return f"Version de {nom} sur PyPI ?" if nom else q+" sur PyPI"
    r = llm.create_chat_completion(messages=[
        {"role":"system","content":"Reformule la question en français en moins de 20 mots pour chercher dans le tutoriel Python. Ne réponds pas."},
        {"role":"user","content":q}], max_tokens=48, temperature=0, seed=42)
    return r["choices"][0]["message"]["content"].strip() or q


def verifier_texte(texte, passages):
    """Contrôle de présence pour une réponse courte de type méthode ou opérateur."""
    extrait = " ".join(p["texte"] for p in passages)
    if texte == REFUS or not texte or not extrait or re.search(r"\b(\w+)(?:,? +\1){2,}\b",texte,re.I):
        return ""
    if texte.strip() in {"+","-","*","**","%","/","//","="} and texte.strip() not in extrait:
        return ""
    for methode in re.findall(r"\b([a-zA-Z_]\w*)\s*\(",texte):
        if methode+"(" not in extrait:
            return ""
    return texte


class Atelier:
    def __init__(self):
        self.rag = Assistant()
        self.llm = Compteur(self.rag.llm)
        self.rag.llm = self.llm
        self.verrou = threading.Lock()

        @tool
        def documents(question: str) -> dict:
            """Chercher une notion dans les trois PDF avec le retriever existant."""
            r = self.rag.repondre(question)
            texte = verifier_texte(r["reponse"], r["sources"])
            refs = [f"{p['fichier']} · p. {p['page']} · {p['id']}" for p in r["sources"]]
            return dict(texte=texte, sources=refs if texte else [], passages=r["passages"],
                        sortie_brute=r["reponse"], etat=r["etat"])

        @tool
        def notes(question: str) -> dict:
            """Calculer un résultat sur les notes fictives en lecture seule."""
            return rechercher_notes(question)

        @tool
        def internet(question: str) -> dict:
            """Chercher des dépôts GitHub ou consulter une version sur PyPI."""
            return web(question)

        self.outils = {"DOC":documents,"SQL":notes,"WEB":internet}
        g = StateGraph(Etat)
        for nom, fonction in [("planifier",self.planifier),("chercher",self.chercher),
                              ("rediger",self.rediger),("reflechir",self.reflechir)]:
            g.add_node(nom,fonction)
        g.add_edge(START,"planifier")
        g.add_conditional_edges("planifier",lambda s:"chercher" if s["file"] else "rediger")
        g.add_conditional_edges("chercher",lambda s:"chercher" if s["file"] and s["actions"]<MAX_ACTIONS else "rediger")
        g.add_edge("rediger","reflechir")
        g.add_edge("reflechir",END)
        self.graphe = g.compile()

    def planifier(self, s):
        blocage = proteger(s["question"])
        q = s["question"]
        if not blocage:
            q = memoire(q, s["precedente"])
        plan = {} if blocage else proposer(self.llm,q)
        trace = [{"action":"Choix du modèle","demande":q,"choix":plan.copy()}]
        for nom, partie in list(plan.items()):
            # L'accès Web n'est ouvert que sur les deux services prévus.
            if nom=="HORS" or (nom=="WEB" and not re.search(r"version|pypi|github|depot|paquet|package|bibliotheque",normaliser(partie))):
                blocage = HORS
                del plan[nom]
        if s["mode"]=="documents" and ("WEB" in plan or "SQL" in plan):
            plan = {k:v for k,v in plan.items() if k=="DOC"}
            blocage = "Le mode PDF seul ne consulte ni les notes ni le Web."
        trace.append({"action":"Plan autorisé","outils":list(plan),"restriction":blocage})
        return dict(demande=q, plan=plan, file=[(k,v,1) for k,v in plan.items()], faits={},
                    actions=0, trace=trace, refus=blocage or (HORS if not plan else ""))

    def chercher(self, s):
        file = s["file"].copy()
        nom,q,essai = file.pop(0)
        trace, faits = s["trace"].copy(), s["faits"].copy()
        debut = time.perf_counter()
        try:
            r = self.outils[nom].invoke({"question":q})
        except Exception as e:
            r = dict(texte="",sources=[],erreur="Échec de la recherche · "+type(e).__name__)
        trace.append(dict(action=nom, requete=q, essai=essai,
                          secondes=round(time.perf_counter()-debut,3), observation=r))
        # Une demande ambiguë nécessite une précision de l’utilisateur.
        if not r["texte"] and not r.get("precision") and essai==1 and s["actions"]+1<MAX_ACTIONS:
            try:
                autre = reformuler(self.llm,nom,q)
                trace.append(dict(action="Reformulation", outil=nom, requete=autre))
                file.append((nom,autre,2))
            except Exception as exc:
                trace.append(dict(action="Reformulation", outil=nom, erreur=type(exc).__name__))
        faits[nom]=r
        return dict(file=file, faits=faits, trace=trace, actions=s["actions"]+1)

    def rediger(self, s):
        faits = {k:v["texte"] for k,v in s["faits"].items() if v["texte"]}
        if len(faits)<2:
            return {"reponse":next(iter(faits.values()),"")}
        # Le LLM ne reçoit ni URL ni texte libre issu d'un site.
        contexte = "\n".join(f"[{k}] {v}" for k,v in faits.items())
        try:
            r = self.llm.create_chat_completion(messages=[
                 dict(role="system",content="Réunis les faits en une ligne par source. Recopie exactement chaque ligne avec son étiquette entre crochets. Aucun ajout."),
                 dict(role="user",content=s["demande"]+"\nFaits vérifiés\n"+contexte)],
                 temperature=0, max_tokens=130, seed=42)
            return {"reponse":r["choices"][0]["message"]["content"].strip()}
        except Exception as exc:
            # La vérification restitue les observations déjà obtenues.
            return {"reponse":"", "trace":s["trace"] + [dict(action="Rédaction",erreur=type(exc).__name__)]}

    def reflechir(self, s):
        # Vérification par rapport aux observations, sans confier les chiffres au modèle.
        lignes, sources = [], []
        for k,v in s["faits"].items():
            if v["texte"] and v["sources"]:
                lignes.append(f"[{k}] "+v["texte"])
                sources.extend(f"[{k}] "+src for src in v["sources"])
            elif k=="SQL":
                lignes.append("[SQL] "+(v.get("erreur") or "Aucune note pour ces critères."))
            elif k=="DOC":
                lignes.append("[DOC] "+(v.get("erreur") or REFUS))
            else:
                lignes.append("[WEB] "+(v.get("erreur") or ECHEC))
        if s["refus"]:
            lignes.append(s["refus"])
        attendu = "\n".join(lignes) or ECHEC
        brouillon = s["reponse"]
        if len(s["faits"])==1 and brouillon:
            brouillon = "["+next(iter(s["faits"]))+"] "+brouillon
        corrige = brouillon != attendu
        bilan = dict(action="Vérification", correction=corrige, brouillon=brouillon,
                     motif="Alignement sur les observations et les sources" if corrige else "Faits conservés")
        return dict(reponse=attendu if corrige else brouillon, sources=sources, trace=s["trace"]+[bilan])

    def demander(self, question, mode="agent", precedente=""):
        if mode not in {"classique","documents","agent"}:
            raise ValueError("Mode inconnu")
        with self.verrou:
            self.llm.modele.reset()
            self.llm.appels=[]
            debut = time.perf_counter()
            if mode=="classique":
                r = self.rag.repondre(question)
                resultat = dict(reponse=r["reponse"],sources=[f"{p['fichier']} · p. {p['page']} · {p['id']}" for p in r["sources"]],
                                 trace=[dict(action="DOC",observation={"passages":r["passages"]})],demande=question)
            else:
                s = self.graphe.invoke(dict(question=question,precedente=precedente,mode=mode),{"recursion_limit":12})
                resultat = {k:s[k] for k in ("reponse","sources","trace","demande")}
            appels = self.llm.appels
            return dict(**resultat,question=question, mode=mode, secondes=round(time.perf_counter()-debut,3),
                        entree=sum(a["entree"] for a in appels),sortie=sum(a["sortie"] for a in appels),
                        appels=len(appels),detail_appels=appels)
