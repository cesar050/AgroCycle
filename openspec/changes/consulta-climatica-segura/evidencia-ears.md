# Evidencia de escenarios EARS — consulta-climatica-segura

## Alcance

Trazabilidad de los 13 escenarios EARS de la capacidad
`clima/consulta-por-parcela`.

Las pruebas utilizan dependencias simuladas (mocks). Esta evidencia
no constituye una prueba de integración con PostgreSQL real.

## Resultados de ejecución

- Backend: 76 pruebas aprobadas (última ejecución reportada).
- Frontend: 18 pruebas aprobadas (ejecución del 10-12-2026).
- Total: 94 pruebas unitarias aprobadas en ejecuciones separadas.
- `git diff --check`: sin errores reportados.

## Matriz de trazabilidad

| N.º | Escenario EARS | Evidencia automatizada | Estado |
|---|---|---|---|
| 1 | Consulta de parcela autorizada | `test_get_clima_agricultor_propietario_retorna_solo_sus_registros` | Aprobada |
| 2 | Consulta de parcela ajena | `test_get_clima_agricultor_no_propietario_devuelve_403_sin_datos` | Aprobada |
| 3 | Consulta sin autenticación | `test_get_clima_sin_jwt_devuelve_401_y_no_consulta_datos` | Aprobada |
| 4 | Consulta con fechas válidas | `test_consulta_filtra_por_parcela_y_fechas`; `test_get_clima_con_fechas_iguales_devuelve_registros` | Aprobada |
| 5 | Consulta con rango de fechas inválido | `test_get_clima_con_rango_invertido_devuelve_400_sin_consultar_datos` | Aprobada |
| 6 | Temporada vinculada a la parcela | `test_get_clima_temporada_vinculada_devuelve_200` | Aprobada |
| 7 | Temporada no vinculada a la parcela | `test_get_clima_temporada_no_vinculada_devuelve_400` | Aprobada |
| 8 | Parcela inexistente | `test_get_clima_parcela_inexistente_devuelve_404` | Aprobada |
| 9 | Periodo sin registros | `test_get_clima_periodo_sin_registros_devuelve_200_vacio` | Aprobada |
| 10 | Consulta de datos existentes sin escrituras implícitas | `test_get_clima_no_ejecuta_operaciones_de_escritura`; `no descarga datos automáticamente al abrir la pantalla`; `no ejecuta cálculos al cargar la pantalla` | Aprobada |
| 11 | Consulta con datos almacenados y procedencia | `test_get_clima_expone_fuente_y_fecha_original`; `test_historial_serializa_created_at`; `muestra la procedencia y fecha de registro del historial` | Aprobada |
| 12 | Servicio meteorológico no disponible con registros almacenados | `test_get_clima_sigue_disponible_tras_fallo_de_actualizacion`; `muestra el aviso HTTP 503 y conserva los registros almacenados` | Aprobada |
| 13 | Datos climáticos ausentes durante indisponibilidad | `informa ausencia de registros cuando Open-Meteo devuelve 503` | Aprobada |

## Ubicación de las pruebas

### Backend

- `backend/tests/unit/climatico/test_climatico_routes.py`
- `backend/tests/unit/climatico/test_consultar_clima.py`
- `backend/tests/unit/climatico/test_pg_dato_climatico_repository.py`
- `backend/tests/unit/climatico/test_historial_climatico_created_at.py`
- `backend/tests/unit/climatico/test_openmeteo_disponibilidad.py`

### Frontend

- `frontend/src/app/features/agricultor/climatico/climatico.component.spec.ts`

## Limitaciones

1. Las pruebas de rutas y repositorios utilizan simulaciones; no se ha
   acreditado una ejecución de integración contra PostgreSQL real.
2. El total de 94 pruebas corresponde a dos ejecuciones separadas,
   no a una ejecución conjunta de toda la aplicación.
3. La regresión completa del proyecto corresponde a la tarea 5.2.
4. Esta matriz acredita los escenarios de consulta definidos en la
   especificación; no certifica la seguridad de todos los endpoints
   climáticos, especialmente las operaciones POST.

## Regresión ampliada — tarea 5.2

Fecha: 10-12-2026.

- Backend: `docker compose exec backend python -m pytest -q tests/unit/`
  - 203 pruebas aprobadas; 0 fallidas; 40 advertencias.
  - Las advertencias indican una clave JWT de prueba de 23 bytes,
    inferior a los 32 bytes recomendados para HMAC-SHA256.
- Frontend: `npm test -- --watch=false`
  - 20 pruebas ejecutadas: 19 aprobadas y 1 fallida.
  - Las 18 pruebas del componente climático aprobaron.
  - Fallo en `src/app/app.spec.ts`, caso `should render title`:
    la prueba espera un `h1` con `Hello, frontend`, pero el elemento
    no está presente en el contenido renderizado.
  - Este fallo ya se había observado antes de la última prueba EARS;
    no se ha demostrado que esté causado por este cambio.

Conclusión: regresión unitaria backend satisfactoria y pruebas
climáticas frontend satisfactorias. La suite frontend completa
mantiene una incidencia conocida fuera del componente climático.
No se realizaron pruebas de integración con PostgreSQL real.

## Corrección adicional de seguridad — autorización del POST

Fecha: 10-12-2026.

Durante la revisión de la tarea 5.3 se identificó que el endpoint
`POST /api/v1/climatico/parcelas/{parcela_id}/clima` comprobaba el rol,
pero no verificaba la propiedad de la parcela antes de descargar y
almacenar datos climáticos.

### Corrección aplicada

- La ruta transmite `rol` y `perfil_id` desde el JWT al caso de uso.
- `DescargarClimaUseCase` comprueba la autorización antes de obtener
  el centroide, consultar Open-Meteo o guardar registros.
- Un agricultor no propietario o sin perfil recibe HTTP 403.
- Un administrador puede actualizar parcelas existentes.
- Un administrador recibe HTTP 404 ante una parcela inexistente.
- Se conserva el manejo de HTTP 503 cuando Open-Meteo no está disponible.

### Pruebas adicionales

Archivo: `backend/tests/unit/climatico/test_climatico_routes.py`.

- `test_post_clima_agricultor_no_propietario_devuelve_403`
- `test_post_clima_agricultor_sin_perfil_devuelve_403`
- `test_post_clima_administrador_parcela_existente_devuelve_200`
- `test_post_clima_administrador_parcela_inexistente_devuelve_404`

Las pruebas de rechazo verifican que no se consulte Open-Meteo
ni se guarden registros climáticos.

### Regresión posterior a la corrección

Comando: `docker compose exec backend python -m pytest -q tests/unit/`

- 207 pruebas aprobadas.
- 0 pruebas fallidas.
- 48 advertencias relacionadas con la longitud de la clave JWT
  utilizada en las pruebas.
- Duración: 3,57 segundos.
- `git diff --check`: sin errores.

### Alcance y limitaciones

La corrección se verificó mediante pruebas unitarias con mocks.
No se realizaron pruebas de integración contra PostgreSQL real.

La matriz EARS anterior sigue correspondiendo a la consulta GET.
La corrección del POST constituye una mejora de seguridad adicional.
El endpoint de pronóstico requiere una revisión de autorización
independiente.
