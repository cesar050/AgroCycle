"""Pruebas de filtros de consulta climática por parcela y fechas."""
from datetime import date
from uuid import UUID
from unittest.mock import MagicMock

from sqlalchemy.dialects import postgresql

from app.infrastructure.models.dato_climatico_model import DatoClimaticoModel
from app.infrastructure.repositories.pg_dato_climatico_repository import (
    PgDatoClimaticoRepository,
)


PARCELA_ID = "11111111-1111-4111-8111-111111111111"
FECHA_INICIO = date(2026, 1, 1)
FECHA_FIN = date(2026, 1, 31)


def preparar_consulta():
    """Simula la sesión y captura los filtros SQLAlchemy."""
    db = MagicMock()
    consulta = db.query.return_value
    consulta.filter.return_value = consulta
    consulta.order_by.return_value = consulta
    consulta.all.return_value = []

    repositorio = PgDatoClimaticoRepository(db)
    resultado = repositorio.listar_por_parcela_y_rango(
        PARCELA_ID, FECHA_INICIO, FECHA_FIN
    )
    return db, consulta, resultado


def compilar_expresion(expresion):
    return str(
        expresion.compile(
            dialect=postgresql.dialect(),
            compile_kwargs={"literal_binds": True},
        )
    )


def test_consulta_filtra_por_parcela_y_fechas():
    db, consulta, resultado = preparar_consulta()

    db.query.assert_called_once_with(DatoClimaticoModel)
    consulta.filter.assert_called_once()

    condiciones = consulta.filter.call_args.args
    assert len(condiciones) == 3

    sql = [compilar_expresion(c) for c in condiciones]

    assert "datos_climaticos.parcela_id =" in sql[0]
    assert str(UUID(PARCELA_ID)) in sql[0]

    assert "datos_climaticos.fecha >=" in sql[1]
    assert "2026-01-01" in sql[1]

    assert "datos_climaticos.fecha <=" in sql[2]
    assert "2026-01-31" in sql[2]

    assert resultado == []


def test_consulta_ordena_por_fecha_ascendente():
    _, consulta, _ = preparar_consulta()

    consulta.order_by.assert_called_once()
    orden = compilar_expresion(
        consulta.order_by.call_args.args[0]
    )

    assert "datos_climaticos.fecha ASC" in orden


def test_consulta_sin_registros_devuelve_lista_vacia():
    _, consulta, resultado = preparar_consulta()

    consulta.all.assert_called_once()
    assert resultado == []


def test_consulta_no_excluye_registros_sin_temporada():
    """La consulta no exige temporada_id para recuperar datos históricos."""
    _, consulta, _ = preparar_consulta()

    condiciones = consulta.filter.call_args.args
    sql = " AND ".join(compilar_expresion(c) for c in condiciones)

    assert len(condiciones) == 3
    assert "datos_climaticos.parcela_id" in sql
    assert "datos_climaticos.fecha" in sql
    assert "temporada_id" not in sql.lower()
