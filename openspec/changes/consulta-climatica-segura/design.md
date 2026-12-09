# Design

## Context

AgroCycle utiliza una arquitectura limpia con Flask, Angular y PostgreSQL/PostGIS. El módulo climático dispone de rutas HTTP, casos de uso, repositorios y componentes para consultar datos meteorológicos por parcela.

La revisión previa identificó que la autorización por rol no equivale necesariamente a la autorización sobre una parcela específica. También se observaron consultas basadas en parcela y fechas, relaciones opcionales con temporadas agrícolas y cálculos que pueden activarse al abrir la pantalla climática.

El diseño responde a los requisitos definidos en `specs/clima/consulta-por-parcela/spec.md` y a la motivación documentada en `proposal.md`.

## Goals / Non-Goals

**Goals:**

- Integrar la autorización por parcela en el flujo de consulta climática.
- Mantener separadas las responsabilidades de las rutas, casos de uso y repositorios.
- Definir un filtrado temporal consistente, incluyendo consultas asociadas a temporadas.
- Garantizar que consultar información climática no produzca modificaciones persistentes.
- Conservar la procedencia de los datos y distinguir entre información almacenada y actualizada.
- Facilitar pruebas automatizadas para los escenarios EARS.

**Non-Goals:**

- Reemplazar Flask, Angular o PostgreSQL/PostGIS.
- Rediseñar completamente el módulo climático.
- Modificar las fórmulas agronómicas FAO-56 o FAO-33.
- Introducir sensores, servicios meteorológicos adicionales o nuevas dependencias.
- Modificar el esquema de base de datos sin una necesidad demostrada.
- Implementar las modificaciones durante la fase de especificación.

## Decisions

### D1. Centralizar la autorización por parcela en el caso de uso

**Decisión:** La consulta verificará la identidad del usuario y su permiso sobre la parcela antes de recuperar los registros climáticos.

La ruta HTTP mantendrá la autenticación y la validación del rol, mientras que la capa de aplicación coordinará la autorización por recurso mediante interfaces de repositorio.

**Justificación:** Evita depender únicamente del rol del usuario y permite reutilizar la misma regla desde distintos puntos de entrada.

**Alternativa descartada:** Realizar toda la autorización directamente en cada ruta Flask, porque duplicaría reglas de acceso.

### D2. Mantener los datos climáticos asociados a parcelas

**Decisión:** La parcela seguirá siendo la referencia principal de los registros meteorológicos. Cuando se consulte una temporada, se verificará su relación con la parcela y se aplicará el periodo correspondiente.

No se exigirá que todos los registros climáticos tengan un identificador de temporada, ya que pueden existir observaciones históricas de una parcela fuera de una temporada específica.

**Justificación:** Permite reutilizar información meteorológica histórica sin duplicarla entre temporadas agrícolas.

**Alternativa descartada:** Exigir una temporada obligatoria para cada registro climático, porque podría excluir datos históricos válidos.

### D3. Validar las fechas antes de consultar el repositorio

**Decisión:** La capa de aplicación comprobará el formato y el orden cronológico del rango solicitado antes de ejecutar la consulta.

Los filtros de parcela y fechas se aplicarán conjuntamente en el acceso a datos.

**Justificación:** Evita consultas ambiguas y reduce el riesgo de devolver registros fuera del periodo solicitado.

**Alternativa descartada:** Delegar toda la validación a la base de datos, porque dificultaría producir mensajes de error comprensibles.

### D4. Separar consultas de operaciones que modifican datos

**Decisión:** El flujo de lectura climática utilizará operaciones sin efectos persistentes. La descarga, actualización o ejecución de cálculos persistentes requerirá una acción explícita y un flujo independiente.

**Justificación:** Evita que abrir una pantalla produzca cambios inesperados en los datos agrícolas.

**Alternativa descartada:** Ejecutar automáticamente operaciones de actualización al consultar el módulo, porque dificulta el control y la trazabilidad de los cambios.

### D5. Utilizar registros almacenados como fuente disponible

**Decisión:** La consulta priorizará los registros climáticos persistidos y conservará su fuente y fecha. Las operaciones de actualización desde Open-Meteo se tratarán por separado.

Cuando una actualización externa falle, la interfaz distinguirá los datos históricos disponibles de los datos que no pudieron actualizarse.

**Justificación:** Reduce la dependencia de la disponibilidad inmediata de servicios externos y evita presentar valores no obtenidos como si fueran reales.

**Alternativa descartada:** Depender exclusivamente de consultas en tiempo real a Open-Meteo.

### D6. Verificar el comportamiento mediante escenarios EARS

**Decisión:** Las pruebas se organizarán a partir de los escenarios de la especificación, incluyendo autorización, filtrado, temporadas, ausencia de datos y ausencia de efectos secundarios.

**Justificación:** Permite establecer trazabilidad entre requisitos, implementación y pruebas.

**Alternativa descartada:** Limitar la verificación a pruebas manuales de la interfaz.

## Risks / Trade-offs

- **[Consultas de parcelas ajenas]** → Verificar autorización por recurso antes de recuperar datos y probar solicitudes con distintos usuarios.
- **[Registros climáticos sin temporada asociada]** → Mantener la parcela como referencia principal y utilizar el periodo de la temporada para filtrar cuando corresponda.
- **[Cambios involuntarios en el flujo actual]** → Separar progresivamente consultas y operaciones persistentes, comprobando los comportamientos existentes.
- **[Datos meteorológicos desactualizados]** → Mostrar la fecha y procedencia de los registros disponibles sin afirmar que fueron actualizados.
- **[Regresiones en otros módulos agrícolas]** → Limitar las modificaciones al alcance definido y ejecutar pruebas de regresión pertinentes.

## Migration Plan

1. Revisar los puntos de entrada, casos de uso y repositorios relacionados con la consulta climática.
2. Incorporar la autorización por parcela y las validaciones de entrada.
3. Ajustar el filtrado temporal y la relación opcional con temporadas agrícolas.
4. Separar las operaciones de lectura de los cálculos o actualizaciones persistentes.
5. Adaptar la interfaz para comunicar estados, procedencia y disponibilidad de datos.
6. Ejecutar pruebas correspondientes a los escenarios EARS y comprobar que no se afectan otros módulos.
7. Integrar los cambios mediante el flujo de Git utilizado por AgroCycle.

**Rollback:** Revertir los cambios de código mediante Git si aparecen regresiones. No se prevén migraciones de esquema de base de datos para este alcance inicial.
