from __future__ import annotations

from fastapi import FastAPI

from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "API corporativa para consulta, ingestão e monitoramento de preços de combustíveis."
    ),
)


@app.get("/health", tags=["Health"], summary="Verifica saúde da API")
async def health_check() -> dict[str, str]:
    """Retorna o status operacional básico da aplicação."""
    return {
        "status": "ok",
        "environment": settings.ENVIRONMENT,
        "version": settings.APP_VERSION,
    }
