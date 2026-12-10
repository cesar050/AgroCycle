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
        patch(
            'app.interfaces.api.routes.climatico_routes.'
            'PgTemporadaParcelaRepository'
        ) as temporada_parcela_repo_class,
        patch(
            'app.interfaces.api.routes.climatico_routes.'
            'PgTemporadaRepository'
        ) as temporada_repo_class,
        patch('app.interfaces.api.routes.climatico_routes.get_db') as get_db,
    ):
        db = MagicMock()
        get_db.return_value = db
        yield SimpleNamespace(
            clima_repo_class=clima_repo_class,
            parcela_repo_class=parcela_repo_class,
            temporada_parcela_repo_class=temporada_parcela_repo_class,
            temporada_repo_class=temporada_repo_class,
            clima=clima_repo_class.return_value,
            temporada_parcelas=temporada_parcela_repo_class.return_value,
            temporadas=temporada_repo_class.return_value,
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


def _solicitar_clima(client, token=None, parametros=None):
    headers = {'Authorization': f'Bearer {token}'} if token else {}
    if parametros is None:
        parametros = 'fecha_inicio=2026-01-01&fecha_fin=2026-01-31'
    return client.get(
        f'/api/v1/climatico/parcelas/{PARCELA_ID}/clima?{parametros}',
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


def _afirmar_fecha_invalida_sin_consulta(response, dependencias_ruta):
    assert response.status_code == 400
    assert 'Fechas inválidas' in response.get_json()['error']
    _afirmar_respuesta_sin_registros(response)
    dependencias_ruta.get_db.assert_not_called()
    dependencias_ruta.clima_repo_class.assert_not_called()
    dependencias_ruta.parcela_repo_class.assert_not_called()
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_not_called()


def test_get_clima_con_formato_de_fecha_invalido_devuelve_400(
    app, client, dependencias_ruta
):
    token = _crear_token(app, rol_id=1)

    response = _solicitar_clima(
        client,
        token,
        'fecha_inicio=01/01/2026&fecha_fin=2026-01-31',
    )

    _afirmar_fecha_invalida_sin_consulta(response, dependencias_ruta)


def test_get_clima_con_valor_de_fecha_invalido_devuelve_400(
    app, client, dependencias_ruta
):
    token = _crear_token(app, rol_id=1)

    response = _solicitar_clima(
        client,
        token,
        'fecha_inicio=2026-01-01&fecha_fin=2026-02-30',
    )

    _afirmar_fecha_invalida_sin_consulta(response, dependencias_ruta)


def test_get_clima_con_rango_invertido_devuelve_400_sin_consultar_datos(
    app, client, dependencias_ruta
):
    token = _crear_token(app, rol_id=1)

    response = _solicitar_clima(
        client,
        token,
        'fecha_inicio=2026-02-01&fecha_fin=2026-01-01',
    )

    assert response.status_code == 400
    assert response.get_json()['error'] == (
        'fecha_inicio debe ser anterior o igual a fecha_fin'
    )
    _afirmar_respuesta_sin_registros(response)
    dependencias_ruta.parcelas.buscar_por_id.assert_not_called()
    dependencias_ruta.parcelas.pertenece_a_agricultor.assert_not_called()
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_not_called()
    dependencias_ruta.db.close.assert_called_once_with()


def test_get_clima_con_fechas_iguales_devuelve_registros(
    app, client, dependencias_ruta
):
    fecha = date(2026, 1, 15)
    dependencias_ruta.parcelas.buscar_por_id.return_value = MagicMock()
    dependencias_ruta.clima.listar_por_parcela_y_rango.return_value = [
        _registro_simulado()
    ]
    token = _crear_token(app, rol_id=1)

    response = _solicitar_clima(
        client,
        token,
        'fecha_inicio=2026-01-15&fecha_fin=2026-01-15',
    )

    _afirmar_respuesta_con_registro(response)
    dependencias_ruta.parcelas.buscar_por_id.assert_called_once_with(PARCELA_ID)
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, fecha, fecha
    )
    dependencias_ruta.db.close.assert_called_once_with()


def test_get_clima_temporada_vinculada_devuelve_200(
    app, client, dependencias_ruta,
):
    dependencias_ruta.parcelas.buscar_por_id.return_value = MagicMock()
    dependencias_ruta.temporada_parcelas.existe_parcela_en_temporada.return_value = True
    dependencias_ruta.temporadas.buscar_por_id.return_value = MagicMock(
        fecha_inicio=date(2026, 1, 10),
        fecha_fin_real=date(2026, 1, 20),
        fecha_fin_estimada=date(2026, 1, 25),
    )
    dependencias_ruta.clima.listar_por_parcela_y_rango.return_value = [
        _registro_simulado()
    ]
    token = _crear_token(app, rol_id=1)

    response = _solicitar_clima(
        client, token,
        'fecha_inicio=2026-01-01&fecha_fin=2026-01-31'
        '&temporada_id=11111111-1111-4111-8111-111111111111',
    )

    assert response.status_code == 200
    assert response.get_json()['total'] == 1
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, date(2026, 1, 10), date(2026, 1, 20)
    )


def test_get_clima_temporada_no_vinculada_devuelve_400(
    app, client, dependencias_ruta,
):
    dependencias_ruta.parcelas.buscar_por_id.return_value = MagicMock()
    dependencias_ruta.temporada_parcelas.existe_parcela_en_temporada.return_value = False
    token = _crear_token(app, rol_id=1)

    response = _solicitar_clima(
        client, token,
        'fecha_inicio=2026-01-01&fecha_fin=2026-01-31'
        '&temporada_id=11111111-1111-4111-8111-111111111111',
    )

    assert response.status_code == 400
    assert 'no está vinculada' in response.get_json()['error']
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_not_called()


def test_get_clima_temporada_uuid_invalido_devuelve_400(
    app, client, dependencias_ruta,
):
    dependencias_ruta.parcelas.buscar_por_id.return_value = MagicMock()
    token = _crear_token(app, rol_id=1)

    response = _solicitar_clima(
        client, token,
        'fecha_inicio=2026-01-01&fecha_fin=2026-01-31'
        '&temporada_id=invalido',
    )

    assert response.status_code == 400
    dependencias_ruta.temporada_parcelas.existe_parcela_en_temporada.assert_not_called()
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_not_called()


def test_get_clima_temporada_sin_interseccion_devuelve_vacio(
    app, client, dependencias_ruta,
):
    dependencias_ruta.parcelas.buscar_por_id.return_value = MagicMock()
    dependencias_ruta.temporada_parcelas.existe_parcela_en_temporada.return_value = True
    dependencias_ruta.temporadas.buscar_por_id.return_value = MagicMock(
        fecha_inicio=date(2025, 1, 1),
        fecha_fin_real=date(2025, 12, 31),
        fecha_fin_estimada=None,
    )
    token = _crear_token(app, rol_id=1)

    response = _solicitar_clima(
        client, token,
        'fecha_inicio=2026-01-01&fecha_fin=2026-01-31'
        '&temporada_id=11111111-1111-4111-8111-111111111111',
    )

    assert response.status_code == 200
    assert response.get_json()['datos'] == []
    assert response.get_json()['total'] == 0
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_not_called()


def test_get_clima_temporada_abierta_respeta_fecha_fin(
    app, client, dependencias_ruta,
):
    dependencias_ruta.parcelas.buscar_por_id.return_value = MagicMock()
    dependencias_ruta.temporada_parcelas.existe_parcela_en_temporada.return_value = True
    dependencias_ruta.temporadas.buscar_por_id.return_value = MagicMock(
        fecha_inicio=date(2026, 1, 10),
        fecha_fin_real=None,
        fecha_fin_estimada=None,
    )
    dependencias_ruta.clima.listar_por_parcela_y_rango.return_value = []
    token = _crear_token(app, rol_id=1)

    response = _solicitar_clima(
        client, token,
        'fecha_inicio=2026-01-01&fecha_fin=2026-01-31'
        '&temporada_id=11111111-1111-4111-8111-111111111111',
    )

    assert response.status_code == 200
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, date(2026, 1, 10), FECHA_FIN
    )

def test_get_clima_no_ejecuta_operaciones_de_escritura(
    app, client, dependencias_ruta,
):
    """GET /clima consulta registros sin modificar la base de datos."""
    dependencias_ruta.parcelas.buscar_por_id.return_value = MagicMock()
    dependencias_ruta.clima.listar_por_parcela_y_rango.return_value = [
        _registro_simulado()
    ]

    token = _crear_token(app, rol_id=1)
    response = _solicitar_clima(client, token)

    assert response.status_code == 200
    assert response.get_json()["total"] == 1

    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, FECHA_INICIO, FECHA_FIN
    )

    # La consulta no debe ejecutar operaciones de escritura.
    dependencias_ruta.db.add.assert_not_called()
    dependencias_ruta.db.add_all.assert_not_called()
    dependencias_ruta.db.delete.assert_not_called()
    dependencias_ruta.db.execute.assert_not_called()
    dependencias_ruta.db.commit.assert_not_called()
    dependencias_ruta.db.flush.assert_not_called()

    # La sesión debe cerrarse al finalizar la solicitud.
    dependencias_ruta.db.close.assert_called_once_with()

def test_get_clima_expone_fuente_y_fecha_original(
    app, client, dependencias_ruta
):
    """GET conserva los metadatos originales del registro."""
    from datetime import datetime, timezone

    fecha_almacenamiento = datetime(
        2026, 4, 16, 9, 30, tzinfo=timezone.utc
    )

    registro = DatoClimatico(
        parcela_id=PARCELA_ID,
        fecha=date(2026, 4, 15),
        precipitacion_mm=12.5,
        fuente='manual',
        created_at=fecha_almacenamiento,
    )

    dependencias_ruta.clima.listar_por_parcela_y_rango.return_value = [
        registro
    ]

    token = _crear_token(app, rol_id=1)
    respuesta = _solicitar_clima(
        client,
        token,
        parametros='fecha_inicio=2026-04-01&fecha_fin=2026-04-30',
    )

    assert respuesta.status_code == 200
    cuerpo = respuesta.get_json()

    assert cuerpo['total'] == 1
    dato = cuerpo['datos'][0]

    assert dato['fecha'] == '2026-04-15'
    assert dato['fuente'] == 'manual'
    assert dato['created_at'] == '2026-04-16T09:30:00+00:00'

    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_called_once()
    dependencias_ruta.db.close.assert_called_once()


def test_get_clima_periodo_sin_registros_devuelve_200_vacio(
    app, client, dependencias_ruta
):
    """Una parcela autorizada sin registros devuelve 200 y lista vacía."""
    dependencias_ruta.parcelas.pertenece_a_agricultor.return_value = True
    dependencias_ruta.clima.listar_por_parcela_y_rango.return_value = []

    token = _crear_token(app, rol_id=2, perfil_id=AGRICULTOR_ID)
    response = _solicitar_clima(client, token)

    assert response.status_code == 200

    cuerpo = response.get_json()
    assert cuerpo['parcela_id'] == PARCELA_ID
    assert cuerpo['datos'] == []
    assert cuerpo['total'] == 0

    dependencias_ruta.parcelas.pertenece_a_agricultor.assert_called_once_with(
        PARCELA_ID, AGRICULTOR_ID
    )
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, FECHA_INICIO, FECHA_FIN
    )

    dependencias_ruta.db.add.assert_not_called()
    dependencias_ruta.db.delete.assert_not_called()
    dependencias_ruta.db.commit.assert_not_called()
    dependencias_ruta.db.flush.assert_not_called()
    dependencias_ruta.db.close.assert_called_once_with()


def test_get_clima_parcela_inexistente_devuelve_404(
    app, client, dependencias_ruta
):
    """Una parcela inexistente devuelve 404 sin consultar datos climáticos."""
    dependencias_ruta.parcelas.buscar_por_id.return_value = None

    token = _crear_token(app, rol_id=1)
    response = _solicitar_clima(client, token)

    assert response.status_code == 404

    cuerpo = response.get_json()
    assert 'error' in cuerpo
    assert 'datos' not in cuerpo

    dependencias_ruta.parcelas.buscar_por_id.assert_called_once_with(
        PARCELA_ID
    )
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_not_called()

    dependencias_ruta.db.add.assert_not_called()
    dependencias_ruta.db.delete.assert_not_called()
    dependencias_ruta.db.commit.assert_not_called()
    dependencias_ruta.db.flush.assert_not_called()
    dependencias_ruta.db.close.assert_called_once_with()


def test_post_clima_openmeteo_no_disponible_devuelve_503(
    app, client, dependencias_ruta
):
    """El POST comunica la indisponibilidad del proveedor externo."""
    from app.infrastructure.external.openmeteo.openmeteo_service import (
        OpenMeteoNoDisponibleError,
    )

    dependencias_ruta.parcelas.pertenece_a_agricultor.return_value = True
    dependencias_ruta.parcelas.obtener_centroide.return_value = (-4.0, -79.0)
    token = _crear_token(app, rol_id=2, perfil_id=AGRICULTOR_ID)

    with patch(
        'app.application.use_cases.climatico.descargar_clima.'
        'obtener_clima_historico',
        side_effect=OpenMeteoNoDisponibleError("Open-Meteo no disponible"),
    ):
        response = client.post(
            f'/api/v1/climatico/parcelas/{PARCELA_ID}/clima',
            json={
                'fecha_inicio': '2026-01-01',
                'fecha_fin': '2026-01-31',
            },
            headers={'Authorization': f'Bearer {token}'},
        )

    assert response.status_code == 503
    cuerpo = response.get_json()
    assert cuerpo['codigo'] == 'SERVICIO_METEOROLOGICO_NO_DISPONIBLE'
    assert cuerpo['consulta_historica_disponible'] is True
    assert 'No se pudieron actualizar' in cuerpo['mensaje']
    dependencias_ruta.clima.guardar_lote.assert_not_called()
    dependencias_ruta.db.close.assert_called_once_with()


def test_post_clima_respuesta_valida_sin_datos_devuelve_200(
    app, client, dependencias_ruta
):
    """Una respuesta vacía válida no debe convertirse en HTTP 503."""
    dependencias_ruta.parcelas.pertenece_a_agricultor.return_value = True
    dependencias_ruta.parcelas.obtener_centroide.return_value = (-4.0, -79.0)
    token = _crear_token(app, rol_id=2, perfil_id=AGRICULTOR_ID)

    with patch(
        'app.application.use_cases.climatico.descargar_clima.'
        'obtener_clima_historico',
        return_value=[],
    ):
        response = client.post(
            f'/api/v1/climatico/parcelas/{PARCELA_ID}/clima',
            json={
                'fecha_inicio': '2026-01-01',
                'fecha_fin': '2026-01-31',
            },
            headers={'Authorization': f'Bearer {token}'},
        )

    assert response.status_code == 200
    cuerpo = response.get_json()
    assert cuerpo['total_descargado'] == 0
    assert cuerpo['total_guardado'] == 0
    dependencias_ruta.clima.guardar_lote.assert_not_called()
    dependencias_ruta.db.close.assert_called_once_with()


def test_get_clima_sigue_disponible_tras_fallo_de_actualizacion(
    app, client, dependencias_ruta
):
    """El fallo del POST no impide leer registros almacenados mediante GET."""
    from app.infrastructure.external.openmeteo.openmeteo_service import (
        OpenMeteoNoDisponibleError,
    )

    dependencias_ruta.parcelas.obtener_centroide.return_value = (-4.0, -79.0)
    dependencias_ruta.parcelas.pertenece_a_agricultor.return_value = True
    dependencias_ruta.clima.listar_por_parcela_y_rango.return_value = [
        _registro_simulado()
    ]

    token = _crear_token(app, rol_id=2, perfil_id=AGRICULTOR_ID)

    with patch(
        'app.application.use_cases.climatico.descargar_clima.'
        'obtener_clima_historico',
        side_effect=OpenMeteoNoDisponibleError("Open-Meteo no disponible"),
    ):
        post_response = client.post(
            f'/api/v1/climatico/parcelas/{PARCELA_ID}/clima',
            json={
                'fecha_inicio': '2026-01-01',
                'fecha_fin': '2026-01-31',
            },
            headers={'Authorization': f'Bearer {token}'},
        )

    get_response = _solicitar_clima(client, token)

    assert post_response.status_code == 503
    _afirmar_respuesta_con_registro(get_response)

    dependencias_ruta.clima.guardar_lote.assert_not_called()
    dependencias_ruta.clima.listar_por_parcela_y_rango.assert_called_once_with(
        PARCELA_ID, FECHA_INICIO, FECHA_FIN
    )
    assert dependencias_ruta.db.close.call_count == 2


def test_post_clima_agricultor_no_propietario_devuelve_403(
    app, client, dependencias_ruta
):
    dependencias_ruta.parcelas.pertenece_a_agricultor.return_value = False
    token = _crear_token(app, rol_id=2, perfil_id=AGRICULTOR_ID)

    with patch(
        'app.application.use_cases.climatico.descargar_clima.'
        'obtener_clima_historico'
    ) as openmeteo:
        response = client.post(
            f'/api/v1/climatico/parcelas/{PARCELA_ID}/clima',
            json={'fecha_inicio': '2026-01-01', 'fecha_fin': '2026-01-31'},
            headers={'Authorization': f'Bearer {token}'},
        )

    assert response.status_code == 403
    openmeteo.assert_not_called()
    dependencias_ruta.parcelas.obtener_centroide.assert_not_called()
    dependencias_ruta.clima.guardar_lote.assert_not_called()
    dependencias_ruta.db.close.assert_called_once_with()


def test_post_clima_agricultor_sin_perfil_devuelve_403(
    app, client, dependencias_ruta
):
    token = _crear_token(app, rol_id=2)

    with patch(
        'app.application.use_cases.climatico.descargar_clima.'
        'obtener_clima_historico'
    ) as openmeteo:
        response = client.post(
            f'/api/v1/climatico/parcelas/{PARCELA_ID}/clima',
            json={'fecha_inicio': '2026-01-01', 'fecha_fin': '2026-01-31'},
            headers={'Authorization': f'Bearer {token}'},
        )

    assert response.status_code == 403
    openmeteo.assert_not_called()
    dependencias_ruta.parcelas.pertenece_a_agricultor.assert_not_called()
    dependencias_ruta.clima.guardar_lote.assert_not_called()
    dependencias_ruta.db.close.assert_called_once_with()


def test_post_clima_administrador_parcela_existente_devuelve_200(
    app, client, dependencias_ruta
):
    dependencias_ruta.parcelas.buscar_por_id.return_value = SimpleNamespace(
        id=PARCELA_ID
    )
    dependencias_ruta.parcelas.obtener_centroide.return_value = (-4.0, -79.0)
    token = _crear_token(app, rol_id=1)

    with patch(
        'app.application.use_cases.climatico.descargar_clima.'
        'obtener_clima_historico',
        return_value=[],
    ) as openmeteo:
        response = client.post(
            f'/api/v1/climatico/parcelas/{PARCELA_ID}/clima',
            json={'fecha_inicio': '2026-01-01', 'fecha_fin': '2026-01-31'},
            headers={'Authorization': f'Bearer {token}'},
        )

    assert response.status_code == 200
    assert response.get_json()['total_descargado'] == 0
    dependencias_ruta.parcelas.buscar_por_id.assert_called_once_with(
        PARCELA_ID
    )
    openmeteo.assert_called_once()
    dependencias_ruta.clima.guardar_lote.assert_not_called()
    dependencias_ruta.db.close.assert_called_once_with()


def test_post_clima_administrador_parcela_inexistente_devuelve_404(
    app, client, dependencias_ruta
):
    dependencias_ruta.parcelas.buscar_por_id.return_value = None
    token = _crear_token(app, rol_id=1)

    with patch(
        'app.application.use_cases.climatico.descargar_clima.'
        'obtener_clima_historico'
    ) as openmeteo:
        response = client.post(
            f'/api/v1/climatico/parcelas/{PARCELA_ID}/clima',
            json={'fecha_inicio': '2026-01-01', 'fecha_fin': '2026-01-31'},
            headers={'Authorization': f'Bearer {token}'},
        )

    assert response.status_code == 404
    openmeteo.assert_not_called()
    dependencias_ruta.parcelas.obtener_centroide.assert_not_called()
    dependencias_ruta.clima.guardar_lote.assert_not_called()
    dependencias_ruta.db.close.assert_called_once_with()
