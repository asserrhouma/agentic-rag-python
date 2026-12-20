"""Lancement local avec python app.py."""
from contextlib import asynccontextmanager
from typing import Literal

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agent import Atelier
from rag import RACINE


@asynccontextmanager
async def demarrage(app):
    app.state.atelier = Atelier()
    yield


app = FastAPI(title="Mémo Python · Atelier", lifespan=demarrage)
app.mount("/corpus",StaticFiles(directory=RACINE/"corpus"),name="corpus")


class Demande(BaseModel):
    question: str = Field(min_length=2,max_length=450,pattern=r"\S")
    precedente: str = Field(default="",max_length=450)
    mode: Literal["classique","documents","agent"] = "agent"


@app.get("/")
def accueil():
    return FileResponse(RACINE/"static"/"index.html")


@app.post("/question")
def question(d: Demande):
    return app.state.atelier.demander(d.question.strip(),d.mode,d.precedente)


if __name__=="__main__":
    uvicorn.run(app,host="127.0.0.1",port=8000)
