"""Prueba HTTP del acceso administrativo al clima, sin base de datos."""
from datetime import date
from unittest.mock import MagicMock, patch

import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from app.domain.entities.dato_climatico import DatoClimatico
from app.interfaces.api.routes.climatico_routes import climatico_bp


USUARIO_ID = '10000000-0000-0000-0000-000000000001'
PARCELA_ID = '30000000-0000-0000-0000-000000000001'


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


def test_get_clima_administrador_retorna_registros_de_parcela_existente(app):
    registro = DatoClimatico(
        parcela_id=PARCELA_ID,
        fecha=date(2026, 1, 15),
        precipitacion_mm=12.5,
        fuente='api',
    )

    with (
        patch(
            'app.interfaces.api.routes.climatico_routes.ConsultarClimaUseCase'
        ) as use_case_class,
        patch('app.interfaces.api.routes.climatico_routes.get_db') as get_db,
    ):
        db = MagicMock()
        get_db.return_value = db
        use_case = use_case_class.return_value
        use_case.ejecutar.return_value = [registro]

        with app.app_context():
            token = create_access_token(
                identity=USUARIO_ID,
                additional_claims={'rol': 1},
            )

        response = app.test_client().get(
            f'/api/v1/climatico/parcelas/{PARCELA_ID}/clima'
            '?fecha_inicio=2026-01-01&fecha_fin=2026-01-31',
            headers={'Authorization': f'Bearer {token}'},
        )

    assert response.status_code == 200
    cuerpo = response.get_json()
    assert set(cuerpo) == {'parcela_id', 'datos', 'total'}
    assert cuerpo['parcela_id'] == PARCELA_ID
    assert cuerpo['total'] == 1
    assert len(cuerpo['datos']) == 1
    assert cuerpo['datos'][0]['fecha'] == '2026-01-15'
    assert cuerpo['datos'][0]['precipitacion_mm'] == 12.5
    assert cuerpo['datos'][0]['fuente'] == 'api'

    use_case_class.assert_called_once()
    use_case.ejecutar.assert_called_once_with(
        parcela_id=PARCELA_ID,
        rol_id=1,
        agricultor_id=None,
        fecha_inicio=date(2026, 1, 1),
        fecha_fin=date(2026, 1, 31),
    )
    db.close.assert_called_once_with()
