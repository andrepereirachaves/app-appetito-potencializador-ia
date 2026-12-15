"""
Entry point para o microsserviço Potencializador IA.
Roda de forma independente, conteinerizado, sem dependência do backend principal.
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from router import router

app = FastAPI(
    title="Potencializador de Cardápio IA",
    description="Microsserviço de IA para análise e melhoria de cardápios com LangChain + OpenAI",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

_origins_env = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")
allowed_origins = [o.strip() for o in _origins_env.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-User-Id"],
)


@app.get("/")
async def root():
    return {"service": "potencializador_ia", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "potencializador_ia"}


app.include_router(router)


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8001))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
