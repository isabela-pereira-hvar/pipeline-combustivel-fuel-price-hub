from __future__ import annotations

import asyncio

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.user import Role

DEFAULT_ROLES: tuple[tuple[str, str], ...] = (
    ("admin", "Gerencia usuários, dispara reprocessamentos e possui acesso total"),
    ("analyst", "Consulta dados e realiza uploads de CSV"),
    ("viewer", "Acesso somente leitura aos preços e estatísticas"),
)


async def seed_roles() -> None:
    """Cria os perfis padrão de RBAC de forma idempotente."""
    async with AsyncSessionLocal() as session:
        existing = set((await session.scalars(select(Role.name))).all())
        for name, description in DEFAULT_ROLES:
            if name not in existing:
                session.add(Role(name=name, description=description))
        await session.commit()


if __name__ == "__main__":
    asyncio.run(seed_roles())
