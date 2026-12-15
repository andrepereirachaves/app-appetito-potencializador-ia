"""
Router do Potencializador de Cardápio IA.
Microsserviço independente — não depende do backend principal.
"""
import os
import json
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

router = APIRouter(prefix="/potencializador", tags=["Menu Enhancer AI"])


# ---------------------------------------------------------------------------
# Auth simples via header (X-User-Id injetado pelo proxy Next.js)
# ---------------------------------------------------------------------------
async def get_user_id(x_user_id: Optional[str] = Header(None)) -> str:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="Não autorizado. Header X-User-Id ausente.")
    return x_user_id


# ---------------------------------------------------------------------------
# Modelos Pydantic
# ---------------------------------------------------------------------------
class ProductInput(BaseModel):
    id: str
    name: str
    description: Optional[str] = None


class AnalyzeRequest(BaseModel):
    products: List[ProductInput]


class ProductSuggestion(BaseModel):
    id: str
    originalName: str
    suggestedName: str
    originalDescription: Optional[str]
    suggestedDescription: str


class SuggestionsOutput(BaseModel):
    suggestions: List[ProductSuggestion]


# ---------------------------------------------------------------------------
# Endpoint principal
# ---------------------------------------------------------------------------
@router.post("/analyze")
async def analyze_menu(
    payload: AnalyzeRequest,
    user_id: str = Depends(get_user_id),
):
    """Analisa e aprimora o cardápio com Inteligência Artificial."""
    if not payload.products:
        return {"suggestions": []}

    openai_api_key = os.environ.get("OPENAI_API_KEY", "")

    # Fallback mock quando a chave não é válida
    if not openai_api_key or "sua-chave-openai" in openai_api_key:
        return _mock_suggestions(payload.products)

    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.prompts import PromptTemplate

        llm = ChatOpenAI(
            model="gpt-4o-mini",
            api_key=openai_api_key,
        ).with_structured_output(SuggestionsOutput)

        prompt = PromptTemplate(
            template=(
                "Você é um especialista em marketing gastronômico de alta conversão. "
                "Melhore os nomes e descrições dos produtos abaixo para torná-los mais "
                "atrativos, apetitosos e vendedores.\n\n"
                "Produtos (JSON):\n{products}\n\n"
                "Para cada produto, crie 'suggestedName' e 'suggestedDescription'. "
                "Use copywriting focado em conversão, evocando sabor, textura e aroma. "
                "Responda exatamente no esquema estruturado requerido."
            ),
            input_variables=["products"],
        )

        chain = prompt | llm
        products_dict = [
            {"id": p.id, "name": p.name, "description": p.description}
            for p in payload.products
        ]
        result: SuggestionsOutput = chain.invoke(
            {"products": json.dumps(products_dict, ensure_ascii=False)}
        )
        return result.model_dump()

    except Exception as exc:
        print(f"[potencializador_ia] Erro ao chamar OpenAI: {exc}")
        return _mock_suggestions(payload.products)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _mock_suggestions(products: List[ProductInput]) -> dict:
    suggestions = []
    for prod in products[:3]:
        suggestions.append(
            {
                "id": prod.id,
                "originalName": prod.name,
                "suggestedName": f"{prod.name} Premium",
                "originalDescription": prod.description,
                "suggestedDescription": (
                    f"Uma deliciosa versão de {prod.name}, preparada com os melhores "
                    "ingredientes para proporcionar uma experiência inesquecível."
                ),
            }
        )
    return {"suggestions": suggestions}
