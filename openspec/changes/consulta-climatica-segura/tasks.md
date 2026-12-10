# Tasks

## 1. Autorización de acceso por parcela

- [x] 1.1 Incorporar la verificación de acceso a la parcela en el caso de uso de consulta climática. Verificar con pruebas automatizadas que un agricultor autorizado obtiene los registros de su parcela.
- [ ] 1.2 Rechazar las consultas de usuarios sin autenticación o sin autorización sobre la parcela. Verificar mediante pruebas HTTP que no se exponen registros de parcelas ajenas.
- [ ] 1.3 Documentar las respuestas de autorización y comprobar que coinciden con los escenarios EARS de seguridad.

## 2. Filtrado temporal y temporadas agrícolas

- [ ] 2.1 Validar el formato y el orden de las fechas solicitadas. Verificar con pruebas que un rango inválido produce una respuesta de error.
- [ ] 2.2 Aplicar conjuntamente los filtros de parcela y rango temporal en la consulta. Verificar que los resultados no contienen registros fuera de los límites solicitados.
- [ ] 2.3 Comprobar la relación entre parcela y temporada cuando se indique una temporada agrícola. Verificar con pruebas los casos de vinculación válida e inválida.
- [ ] 2.4 Documentar las reglas de consulta por temporada y comprobar que permiten utilizar registros históricos sin identificador de temporada.

## 3. Integridad de las operaciones de consulta

- [ ] 3.1 Separar el flujo de consulta climática de las operaciones de descarga, actualización y cálculos persistentes. Verificar que consultar los datos no modifica registros.
- [ ] 3.2 Ajustar el comportamiento de la pantalla climática para evitar cálculos persistentes implícitos al abrirla. Verificar mediante pruebas del componente que la carga inicial no ejecuta operaciones de modificación.
- [ ] 3.3 Documentar las acciones explícitas que permiten actualizar o recalcular información y verificar que son independientes de la consulta.

## 4. Disponibilidad y presentación de datos climáticos

- [ ] 4.1 Conservar y exponer la fuente y fecha de los registros climáticos consultados. Verificar mediante pruebas de respuesta que los metadatos corresponden a los registros almacenados.
- [ ] 4.2 Gestionar las consultas autorizadas sin registros y las parcelas inexistentes. Verificar mediante pruebas que se distinguen los resultados vacíos de los recursos no disponibles.
- [ ] 4.3 Presentar los registros almacenados cuando falle la actualización meteorológica externa. Verificar con una prueba simulando la indisponibilidad de Open-Meteo.
- [ ] 4.4 Mostrar en Angular el estado de disponibilidad y procedencia de los datos. Verificar que la interfaz no presenta valores inventados cuando faltan registros.

## 5. Verificación de integración

- [ ] 5.1 Ejecutar los escenarios EARS de consulta climática y registrar la correspondencia entre requisitos y pruebas. Verificar que los 13 escenarios cuentan con evidencia de ejecución.
- [ ] 5.2 Ejecutar las pruebas de regresión pertinentes del backend y frontend. Verificar que las funcionalidades climáticas existentes continúan operativas.
- [ ] 5.3 Revisar las modificaciones mediante Git y comprobar que no incluyen cambios ajenos al alcance de consulta-climatica-segura.

## Workflow follow-up

- Revisar el cumplimiento de los requisitos antes de considerar el cambio terminado.
- Archivar el cambio en OpenSpec únicamente después de completar su implementación, pruebas y revisión.
