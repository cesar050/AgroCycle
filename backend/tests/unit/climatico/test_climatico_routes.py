"""Pruebas HTTP de autorizacion para la consulta climatica por parcela."""
from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from app.domain.entities.dato_climatico import DatoClimatico
from app.interfaces.api.routes.climatico_routes import climatico_bp


USUARIO_ID = '10000000-0000-0000-0000-000000000001'
AGRICULTOR_ID = '20000000-0000-0000-0000-000000000001'
AGRONOMO_ID = '40000000-0000-0000-0000-000000000001'
PARCELA_ID = '30000000-0000-0000-0000-000000000001'
FECHA_INICIO = date(2026, 1, 1)
FECHA_FIN = date(2026, 1, 31)


@pytest.fixture
def app():
    app = Flask(__name__)
    app.config.update(
        TESTING=True,
        JWT_SECRET_KEY='clave-solo-para-pruebas',
    )
    JWTManager(app)
    app.register_blueprint(climatico_bp, url_prefix='/api/v1/climatico')
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def dependencias_ruta():
    with (
        patch(
            'app.interfaces.api.routes.climatico_routes.'
            'PgDatoClimaticoRepository'
        ) as clima_repo_class,
        patch(
            'app.interfaces.api.routes.climatico_routes.PgParcelaRepository'
        ) as parcela_repo_class,
        patch('app.interfaces.api.routes.climatico_routes.get_db') as get_db,
    ):
        db = MagicMock()
        get_db.return_value = db
        yield SimpleNamespace(
            clima_repo_class=clima_repo_class,
            parcela_repo_class=parcela_repo_class,
            clima=clima_repo_class.return_value,
            parcelas=parcela_repo_class.return_value,
            get_db=get_db,
            db=db,
        )


def _crear_token(app, rol_id, perfil_id=None):
    claims = {'rol': rol_id}
    if perfil_id is not None:
        claims['perfil_id'] = perfil_id
    with app.app_context():
        return create_access_token(
            identity=USUARIO_ID,
            additional_claims=claims,
        )


def _solicitar_clima(client, token=None):
    headers = {'Authorization': f'Bearer {token}'} if token else {}
    return client.get(
        f'/api/v1/climatico/parcelas/{PARCELA_ID}/clima'
        '?fecha_inicio=2026-01-01&fecha_fin=2026-01-31',
        headers=headers,
    )


def _registro_simulado():
    return DatoClimatico(
        parcela_id=PARCELA_ID,
        fecha=date(2026, 1, 15),
        precipitacion_mm=12.5,
        fuente='api',
    )


def _afirmar_respuesta_con_registro(response):
    assert response.status_code == 200
    cuerpo = response.get_json()
    assert set(cuerpo) == {'parcela_id', 'datos', 'total'}
    assert cuerpo['parcela_id'] == PARCELA_ID
    assert cuerpo['total'] == 1
    assert len(cuerpo['datos']) == 1
    assert cuerpo['datos'][0]['fecha'] == '2026-01-15'
    assert cuerpo['datos'][0]['precipitacion_mm'] == 12.5
    assert cuerpo['datos'][0]['fuente'] == 'api'


def _afirmar_respuesta_sin_registros(response):
    cuerpo = response.get_json()
    assert cuerpo is not None
    assert 'datos' not in cuerpo
    assert 'total' not in cuerpo
    assert b'precipitacion_mm' not in response.data


def test_get_clima_sin_jwt_devuelve_401_y_no_consulta_datos(
    client, dependencias_ruta
):
    response = _solicitar_clima(client)

    assert response.status_code == 401
    _afirmar_respuesta_sin_registros(response)
    dependencias_ruta.get_db.assert_not_called()
    dependencias_ruta.clima_repo_class.assert_not_called()
    dependencias_ruta.parcela_repo_class.assert_not_called()
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_not_called()


def test_get_clima_agricultor_propietario_retorna_solo_sus_registros(
    app, client, dependencias_ruta
):
    dependencias_ruta.parcelas.pertenece_a_agricultor.return_value = True
    dependencias_ruta.clima.listar_por_parcela_y_rango.return_value = [
        _registro_simulado()
    ]
    token = _crear_token(app, rol_id=2, perfil_id=AGRICULTOR_ID)

    response = _solicitar_clima(client, token)

    _afirmar_respuesta_con_registro(response)
    dependencias_ruta.parcelas.pertenece_a_agricultor.assert_called_once_with(
        PARCELA_ID, AGRICULTOR_ID
    )
    dependencias_ruta.parcelas.buscar_por_id.assert_not_called()
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, FECHA_INICIO, FECHA_FIN
    )
    dependencias_ruta.db.close.assert_called_once_with()


def test_get_clima_agricultor_no_propietario_devuelve_403_sin_datos(
    app, client, dependencias_ruta
):
    dependencias_ruta.parcelas.pertenece_a_agricultor.return_value = False
    token = _crear_token(app, rol_id=2, perfil_id=AGRICULTOR_ID)

    response = _solicitar_clima(client, token)

    assert response.status_code == 403
    _afirmar_respuesta_sin_registros(response)
    dependencias_ruta.parcelas.pertenece_a_agricultor.assert_called_once_with(
        PARCELA_ID, AGRICULTOR_ID
    )
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_not_called()
    dependencias_ruta.db.close.assert_called_once_with()


def test_get_clima_agronomo_devuelve_403_por_rol_sin_consultar_datos(
    app, client, dependencias_ruta
):
    token = _crear_token(app, rol_id=3, perfil_id=AGRONOMO_ID)

    response = _solicitar_clima(client, token)

    assert response.status_code == 403
    assert 'Acceso denegado' in response.get_json()['error']
    _afirmar_respuesta_sin_registros(response)
    dependencias_ruta.get_db.assert_not_called()
    dependencias_ruta.clima_repo_class.assert_not_called()
    dependencias_ruta.parcela_repo_class.assert_not_called()
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_not_called()


def test_get_clima_administrador_retorna_registros_de_parcela_existente(
    app, client, dependencias_ruta
):
    dependencias_ruta.parcelas.buscar_por_id.return_value = MagicMock()
    dependencias_ruta.clima.listar_por_parcela_y_rango.return_value = [
        _registro_simulado()
    ]
    token = _crear_token(app, rol_id=1)

    response = _solicitar_clima(client, token)

    _afirmar_respuesta_con_registro(response)
    dependencias_ruta.parcelas.buscar_por_id.assert_called_once_with(PARCELA_ID)
    dependencias_ruta.parcelas.pertenece_a_agricultor.assert_not_called()
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, FECHA_INICIO, FECHA_FIN
    )
    dependencias_ruta.db.close.assert_called_once_with()
