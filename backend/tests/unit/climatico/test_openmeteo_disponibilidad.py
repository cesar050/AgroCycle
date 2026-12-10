"""Pruebas de disponibilidad del proveedor Open-Meteo."""
from datetime import date
from unittest.mock import MagicMock

import pytest
import requests

from app.infrastructure.external.openmeteo import openmeteo_service


FECHA_INICIO = date(2026, 4, 1)
FECHA_FIN = date(2026, 4, 3)


def test_timeout_openmeteo_lanza_excepcion_especifica(monkeypatch):
    """Un timeout no debe confundirse con ausencia de registros."""
    def simular_timeout(*args, **kwargs):
        raise requests.exceptions.Timeout("Tiempo agotado")

    monkeypatch.setattr(
        openmeteo_service.requests,
        "get",
        simular_timeout,
    )

    with pytest.raises(
        openmeteo_service.OpenMeteoNoDisponibleError
    ):
        openmeteo_service.obtener_clima_historico(
            -4.0, -79.0, FECHA_INICIO, FECHA_FIN
        )


def test_respuesta_valida_sin_datos_devuelve_lista_vacia(monkeypatch):
    """Una respuesta válida sin datos no representa un fallo de conexión."""
    respuesta = MagicMock()
    respuesta.raise_for_status.return_value = None
    respuesta.json.return_value = {}

    monkeypatch.setattr(
        openmeteo_service.requests,
        "get",
        lambda *args, **kwargs: respuesta,
    )

    resultado = openmeteo_service.obtener_clima_historico(
        -4.0, -79.0, FECHA_INICIO, FECHA_FIN
    )

    assert resultado == []
    respuesta.raise_for_status.assert_called_once()


def test_error_conexion_openmeteo_lanza_excepcion_especifica(monkeypatch):
    """Un fallo de conexión debe comunicarse como indisponibilidad."""
    def simular_error(*args, **kwargs):
        raise requests.exceptions.ConnectionError("Sin conexión")

    monkeypatch.setattr(
        openmeteo_service.requests,
        "get",
        simular_error,
    )

    with pytest.raises(
        openmeteo_service.OpenMeteoNoDisponibleError
    ):
        openmeteo_service.obtener_clima_historico(
            -4.0, -79.0, FECHA_INICIO, FECHA_FIN
        )
