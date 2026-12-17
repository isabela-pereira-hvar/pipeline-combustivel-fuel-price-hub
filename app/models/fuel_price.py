from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Date, DateTime, Index, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class FuelPrice(Base):
    """Preços de combustíveis normalizados por estado/cidade/data."""

    __tablename__ = "fuel_prices"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    estado: Mapped[str] = mapped_column(String(2), nullable=False)
    # String vazia representa coleta estadual, evitando múltiplos NULLs na UNIQUE do MySQL.
    cidade: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    combustivel: Mapped[str] = mapped_column(String(30), nullable=False)
    preco: Mapped[Decimal] = mapped_column(Numeric(8, 3), nullable=False)
    data_referencia: Mapped[date] = mapped_column(Date, nullable=False)
    fonte: Mapped[str] = mapped_column(String(50), nullable=False, default="api")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "estado",
            "cidade",
            "combustivel",
            "data_referencia",
            name="uq_fuel_prices_chave",
        ),
        Index(
            "ix_fuel_prices_estado_comb_data",
            "estado",
            "combustivel",
            "data_referencia",
        ),
        Index("ix_fuel_prices_data_referencia", "data_referencia"),
    )
