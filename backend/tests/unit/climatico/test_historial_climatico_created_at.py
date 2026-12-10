"""
Pruebas de serialización de procedencia y fecha de registro
del historial climático CU-CLI-006.
"""
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.application.use_cases.climatico.historial_climatico import (
    HistorialClimaticoUseCase,
)


@pytest.mark.parametrize(
    "fecha_registro, esperado",
    [
        (
            datetime(2026, 4, 16, 9, 30, tzinfo=timezone.utc),
            "2026-04-16T09:30:00+00:00",
        ),
        (None, None),
    ],
)
def test_historial_serializa_created_at(fecha_registro, esperado):
    db = MagicMock()
    registro = SimpleNamespace(
        fecha=date(2026, 4, 15),
        precipitacion_mm=12.5,
        temperatura_max_c=28.0,
        temperatura_min_c=18.0,
        temperatura_promedio_c=23.0,
        humedad_relativa_porcentaje=65.0,
        evapotranspiracion_mm=3.2,
        velocidad_viento_km_h=5.0,
        radiacion_solar_mj_m2=18.0,
        fuente="api",
        created_at=fecha_registro,
    )
    db.execute.return_value.fetchall.return_value = [registro]

    caso_uso = HistorialClimaticoUseCase(db=db)
    datos = caso_uso._obtener_datos(
        parcela_id="11111111-1111-4111-8111-111111111111",
        fecha_inicio=None,
        fecha_fin=None,
        fuente=None,
        limite=12,
        offset=0,
    )

    assert len(datos) == 1
    assert datos[0]["fuente"] == "api"
    assert datos[0]["created_at"] == esperado
    assert datos[0]["fecha"] == "2026-04-15"
    db.execute.assert_called_once()
