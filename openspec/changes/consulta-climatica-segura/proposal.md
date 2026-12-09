# Proposal

## Why

La consulta de datos climáticos de AgroCycle requiere garantizar que cada agricultor acceda únicamente a la información de sus parcelas autorizadas y que los resultados correspondan al periodo solicitado. La revisión del código existente identificó diferencias entre los mecanismos de autorización de los endpoints climáticos y la necesidad de definir explícitamente el comportamiento de las consultas por parcela y temporada.

## What Changes

- Establecer una verificación de autorización por recurso para impedir que un usuario consulte datos climáticos de parcelas ajenas o no compartidas.
- Definir la consulta de registros climáticos por parcela y rango de fechas, respetando la relación con las temporadas agrícolas cuando corresponda.
- Establecer respuestas claras ante parcelas inexistentes, periodos inválidos, ausencia de datos y accesos no autorizados.
- Garantizar que la operación de consulta climática no modifique registros ni desencadene cálculos persistentes de manera implícita.
- Definir el uso de datos climáticos previamente almacenados y la comunicación de su procedencia y vigencia cuando no esté disponible el servicio meteorológico.

## Capabilities

### New Capabilities

- `clima/consulta-por-parcela`: Consulta autorizada y consistente de datos climáticos asociados a parcelas agrícolas, con filtros temporales, control de acceso, manejo de datos disponibles y trazabilidad de la información.

### Modified Capabilities

Ninguna. AgroCycle todavía no dispone de especificaciones OpenSpec registradas.

## Impact

- **Backend:** rutas climáticas de Flask, casos de uso de consulta, repositorios de datos climáticos y mecanismos de autorización por parcela.
- **Frontend:** servicio y componente climático de Angular, especialmente la selección de parcela, los filtros temporales y los estados de consulta.
- **Base de datos:** consultas sobre registros climáticos y relaciones entre parcelas y temporadas, sin proponer inicialmente cambios de esquema.
- **APIs externas:** Open-Meteo como fuente meteorológica, conservando los registros históricos disponibles.
- **Trazabilidad:** CU-CLI-001, RF-CLI-001, RF-CLI-003, RNF-SEG-001 y RNF-DIS-002.
- **Dependencias:** no se prevé incorporar nuevas bibliotecas ni modificar las tecnologías existentes.
