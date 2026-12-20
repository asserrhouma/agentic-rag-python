"""Recherche externe limitée aux métadonnées de PyPI et à GitHub Search."""
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from base import normaliser


class SansRedirection(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def obtenir(url):
    requete = Request(url, headers={"User-Agent": "MemoPythonAtelier/1.0"})
    with build_opener(SansRedirection).open(requete, timeout=12) as r:
        data = r.read(12_000_001)
        if len(data)>12_000_000:
            raise ValueError("Réponse Web trop volumineuse")
        return json.loads(data)


def paquet(question):
    q = normaliser(question)
    for regex in [r"(?:version|paquet|package|bibliotheque)(?: actuelle| stable| publiee| disponible| recente)* (?:de |du |d['’])?([a-z0-9][a-z0-9._-]{0,63})",
                  r"([a-z0-9][a-z0-9._-]{0,63}) sur pypi",r"pypi (?:de |pour )?([a-z0-9][a-z0-9._-]{0,63})"]:
        m = re.search(regex,q)
        if m and m[1] not in {"sur","de","du","la","le","paquet","package","pypi","pour"}:
            return m[1].strip("._-")
    return ""


def web(question):
    q = normaliser(question)
    date = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if "github" in q or "depot" in q:
        mots = [m for m in re.findall(r"[a-z0-9-]{3,30}",q) if m not in
                "github cherche chercher donne trouve moi sur des pour les quels depots depot dans python projets projet autour avec recherche".split()]
        if not mots:
            return dict(texte="",sources=[],erreur="Précise le sujet de la recherche GitHub.")
        terme = " ".join(mots[:4])
        url = "https://api.github.com/search/repositories?" + urlencode({"q":terme+" language:python", "per_page":3})
        items = obtenir(url)["items"]
        noms = [x["full_name"] for x in items if re.fullmatch(r"[\w.-]+/[\w.-]+",x["full_name"])]
        return dict(texte=", ".join(noms), sources=["https://github.com/"+n for n in noms],
                    recherche=url, date=date)
    nom = paquet(question)
    if not nom:
        return dict(texte="", sources=[],erreur="Quel paquet Python faut-il vérifier sur PyPI ?")
    url = "https://pypi.org/pypi/"+nom+"/json"
    try:
        info = obtenir(url)["info"]
    except HTTPError as e:
        if e.code == 404:
            return dict(texte="", sources=[], recherche=url, date=date, erreur="Paquet introuvable sur PyPI.")
        raise
    version = info["version"]
    if not re.fullmatch(r"[a-zA-Z0-9_.!+-]{1,80}",version):
        raise ValueError("Version inattendue")
    return dict(texte=f"{nom} sur PyPI · version {version}", sources=["https://pypi.org/project/"+nom+"/"],
                version=version, paquet=nom, recherche=url, date=date)
