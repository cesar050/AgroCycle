"""
Tests unitarios — ConsultarClimaUseCase
Valida la autorizacion por rol y parcela antes de consultar datos climaticos.
"""
from datetime import date
from unittest.mock import MagicMock

import pytest

from app.application.use_cases.climatico.consultar_clima import (
    ConsultarClimaUseCase,
    ROL_ADMINISTRADOR,
    ROL_AGRICULTOR,
)
from app.domain.entities.dato_climatico import DatoClimatico
from app.domain.exceptions import ParcelaNoEncontradaError


PARCELA_ID = 'parcela-1'
AGRICULTOR_ID = 'agricultor-1'
FECHA_INICIO = date(2026, 1, 1)
FECHA_FIN = date(2026, 1, 31)


@pytest.fixture
def dato_climatico_repo():
    return MagicMock()


@pytest.fixture
def parcela_repo():
    return MagicMock()


@pytest.fixture
def caso_uso(dato_climatico_repo, parcela_repo):
    return ConsultarClimaUseCase(dato_climatico_repo, parcela_repo)


def _registros():
    return [
        DatoClimatico(
            parcela_id=PARCELA_ID,
            fecha=date(2026, 1, 15),
            precipitacion_mm=12.5,
            fuente='api',
        )
    ]


def test_administrador_con_parcela_existente_obtiene_registros(
    caso_uso, dato_climatico_repo, parcela_repo
):
    registros = _registros()
    parcela_repo.buscar_por_id.return_value = MagicMock()
    dato_climatico_repo.listar_por_parcela_y_rango.return_value = registros

    resultado = caso_uso.ejecutar(
        parcela_id=PARCELA_ID,
        rol_id=ROL_ADMINISTRADOR,
        fecha_inicio=FECHA_INICIO,
        fecha_fin=FECHA_FIN,
    )

    assert resultado == registros
    parcela_repo.buscar_por_id.assert_called_once_with(PARCELA_ID)
    parcela_repo.pertenece_a_agricultor.assert_not_called()
    dato_climatico_repo.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, FECHA_INICIO, FECHA_FIN
    )


def test_administrador_con_parcela_inexistente_no_consulta_datos(
    caso_uso, dato_climatico_repo, parcela_repo
):
    parcela_repo.buscar_por_id.return_value = None

    with pytest.raises(ParcelaNoEncontradaError, match='Parcela no encontrada'):
        caso_uso.ejecutar(
            parcela_id=PARCELA_ID,
            rol_id=ROL_ADMINISTRADOR,
            fecha_inicio=FECHA_INICIO,
            fecha_fin=FECHA_FIN,
        )

    parcela_repo.buscar_por_id.assert_called_once_with(PARCELA_ID)
    parcela_repo.pertenece_a_agricultor.assert_not_called()
    dato_climatico_repo.listar_por_parcela_y_rango.assert_not_called()


def test_agricultor_propietario_obtiene_los_registros_de_su_parcela(
    caso_uso, dato_climatico_repo, parcela_repo
):
    registros = _registros()
    parcela_repo.pertenece_a_agricultor.return_value = True
    dato_climatico_repo.listar_por_parcela_y_rango.return_value = registros

    resultado = caso_uso.ejecutar(
        parcela_id=PARCELA_ID,
        rol_id=ROL_AGRICULTOR,
        agricultor_id=AGRICULTOR_ID,
        fecha_inicio=FECHA_INICIO,
        fecha_fin=FECHA_FIN,
    )

    assert resultado == registros
    parcela_repo.buscar_por_id.assert_not_called()
    parcela_repo.pertenece_a_agricultor.assert_called_once_with(
        PARCELA_ID, AGRICULTOR_ID
    )
    dato_climatico_repo.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, FECHA_INICIO, FECHA_FIN
    )


def test_agricultor_ajeno_no_consulta_datos_climaticos(
    caso_uso, dato_climatico_repo, parcela_repo
):
    parcela_repo.pertenece_a_agricultor.return_value = False

    with pytest.raises(PermissionError, match='No tienes permiso'):
        caso_uso.ejecutar(
            parcela_id=PARCELA_ID,
            rol_id=ROL_AGRICULTOR,
            agricultor_id=AGRICULTOR_ID,
            fecha_inicio=FECHA_INICIO,
            fecha_fin=FECHA_FIN,
        )

    parcela_repo.buscar_por_id.assert_not_called()
    parcela_repo.pertenece_a_agricultor.assert_called_once_with(
        PARCELA_ID, AGRICULTOR_ID
    )
    dato_climatico_repo.listar_por_parcela_y_rango.assert_not_called()
