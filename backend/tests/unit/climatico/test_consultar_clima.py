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
def temporada_parcela_repo():
    return MagicMock()


@pytest.fixture
def temporada_repo():
    return MagicMock()


@pytest.fixture
def caso_uso(
    dato_climatico_repo,
    parcela_repo,
    temporada_parcela_repo,
    temporada_repo,
):
    return ConsultarClimaUseCase(
        dato_climatico_repo,
        parcela_repo,
        temporada_parcela_repo,
        temporada_repo,
    )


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


def test_rango_con_fecha_inicio_posterior_no_consulta_datos(
    caso_uso, dato_climatico_repo, parcela_repo
):
    with pytest.raises(
        ValueError,
        match='fecha_inicio debe ser anterior o igual a fecha_fin',
    ):
        caso_uso.ejecutar(
            parcela_id=PARCELA_ID,
            rol_id=ROL_ADMINISTRADOR,
            fecha_inicio=FECHA_FIN,
            fecha_fin=FECHA_INICIO,
        )

    parcela_repo.buscar_por_id.assert_not_called()
    parcela_repo.pertenece_a_agricultor.assert_not_called()
    dato_climatico_repo.listar_por_parcela_y_rango.assert_not_called()


def test_fechas_iguales_permiten_consultar_registros(
    caso_uso, dato_climatico_repo, parcela_repo
):
    fecha = date(2026, 1, 15)
    registros = _registros()
    parcela_repo.buscar_por_id.return_value = MagicMock()
    dato_climatico_repo.listar_por_parcela_y_rango.return_value = registros

    resultado = caso_uso.ejecutar(
        parcela_id=PARCELA_ID,
        rol_id=ROL_ADMINISTRADOR,
        fecha_inicio=fecha,
        fecha_fin=fecha,
    )

    assert resultado == registros
    parcela_repo.buscar_por_id.assert_called_once_with(PARCELA_ID)
    dato_climatico_repo.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, fecha, fecha
    )


def test_temporada_vinculada_limita_periodo(
    caso_uso, parcela_repo, temporada_parcela_repo,
    temporada_repo, dato_climatico_repo,
):
    parcela_repo.buscar_por_id.return_value = MagicMock()
    temporada_parcela_repo.existe_parcela_en_temporada.return_value = True
    temporada_repo.buscar_por_id.return_value = MagicMock(
        fecha_inicio=date(2026, 1, 10),
        fecha_fin_real=date(2026, 1, 20),
        fecha_fin_estimada=date(2026, 1, 25),
    )
    registros = _registros()
    dato_climatico_repo.listar_por_parcela_y_rango.return_value = registros
    temporada_id = "11111111-1111-4111-8111-111111111111"

    resultado = caso_uso.ejecutar(
        PARCELA_ID, ROL_ADMINISTRADOR, FECHA_INICIO, FECHA_FIN,
        temporada_id=temporada_id,
    )

    assert resultado == registros
    temporada_parcela_repo.existe_parcela_en_temporada.assert_called_once_with(
        PARCELA_ID, temporada_id
    )
    dato_climatico_repo.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, date(2026, 1, 10), date(2026, 1, 20)
    )


def test_temporada_no_vinculada_rechaza_consulta(
    caso_uso, parcela_repo, temporada_parcela_repo,
    temporada_repo, dato_climatico_repo,
):
    parcela_repo.buscar_por_id.return_value = MagicMock()
    temporada_parcela_repo.existe_parcela_en_temporada.return_value = False

    with pytest.raises(ValueError, match="no está vinculada"):
        caso_uso.ejecutar(
            PARCELA_ID, ROL_ADMINISTRADOR, FECHA_INICIO, FECHA_FIN,
            temporada_id="11111111-1111-4111-8111-111111111111",
        )

    temporada_repo.buscar_por_id.assert_not_called()
    dato_climatico_repo.listar_por_parcela_y_rango.assert_not_called()


def test_temporada_uuid_invalido_rechaza_consulta(
    caso_uso, parcela_repo, temporada_parcela_repo,
    dato_climatico_repo,
):
    parcela_repo.buscar_por_id.return_value = MagicMock()

    with pytest.raises(ValueError, match="UUID válido"):
        caso_uso.ejecutar(
            PARCELA_ID, ROL_ADMINISTRADOR, FECHA_INICIO, FECHA_FIN,
            temporada_id="no-es-uuid",
        )

    temporada_parcela_repo.existe_parcela_en_temporada.assert_not_called()
    dato_climatico_repo.listar_por_parcela_y_rango.assert_not_called()


def test_temporada_sin_interseccion_devuelve_vacio(
    caso_uso, parcela_repo, temporada_parcela_repo,
    temporada_repo, dato_climatico_repo,
):
    parcela_repo.buscar_por_id.return_value = MagicMock()
    temporada_parcela_repo.existe_parcela_en_temporada.return_value = True
    temporada_repo.buscar_por_id.return_value = MagicMock(
        fecha_inicio=date(2025, 1, 1),
        fecha_fin_real=date(2025, 12, 31),
        fecha_fin_estimada=None,
    )

    resultado = caso_uso.ejecutar(
        PARCELA_ID, ROL_ADMINISTRADOR, FECHA_INICIO, FECHA_FIN,
        temporada_id="11111111-1111-4111-8111-111111111111",
    )

    assert resultado == []
    dato_climatico_repo.listar_por_parcela_y_rango.assert_not_called()


def test_temporada_abierta_respeta_fin_solicitado(
    caso_uso, parcela_repo, temporada_parcela_repo,
    temporada_repo, dato_climatico_repo,
):
    parcela_repo.buscar_por_id.return_value = MagicMock()
    temporada_parcela_repo.existe_parcela_en_temporada.return_value = True
    temporada_repo.buscar_por_id.return_value = MagicMock(
        fecha_inicio=date(2026, 1, 10),
        fecha_fin_real=None,
        fecha_fin_estimada=None,
    )
    dato_climatico_repo.listar_por_parcela_y_rango.return_value = []

    caso_uso.ejecutar(
        PARCELA_ID, ROL_ADMINISTRADOR, FECHA_INICIO, FECHA_FIN,
        temporada_id="11111111-1111-4111-8111-111111111111",
    )

    dato_climatico_repo.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, date(2026, 1, 10), FECHA_FIN
    )


def test_sin_temporada_no_consulta_repositorios_de_temporada(
    caso_uso, parcela_repo, temporada_parcela_repo,
    temporada_repo, dato_climatico_repo,
):
    parcela_repo.buscar_por_id.return_value = MagicMock()
    dato_climatico_repo.listar_por_parcela_y_rango.return_value = []

    caso_uso.ejecutar(
        PARCELA_ID, ROL_ADMINISTRADOR, FECHA_INICIO, FECHA_FIN,
    )

    temporada_parcela_repo.existe_parcela_en_temporada.assert_not_called()
    temporada_repo.buscar_por_id.assert_not_called()
    dato_climatico_repo.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, FECHA_INICIO, FECHA_FIN
    )


def test_agricultor_ajeno_no_verifica_temporada(
    caso_uso, parcela_repo, temporada_parcela_repo,
    dato_climatico_repo,
):
    parcela_repo.pertenece_a_agricultor.return_value = False

    with pytest.raises(PermissionError):
        caso_uso.ejecutar(
            PARCELA_ID, ROL_AGRICULTOR, FECHA_INICIO, FECHA_FIN,
            agricultor_id=AGRICULTOR_ID,
            temporada_id="11111111-1111-4111-8111-111111111111",
        )

    temporada_parcela_repo.existe_parcela_en_temporada.assert_not_called()
    dato_climatico_repo.listar_por_parcela_y_rango.assert_not_called()
