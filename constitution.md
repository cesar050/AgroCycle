# Constitución del Proyecto AgroCycle

**Versión:** 1.0.0
**Estado:** Aprobada
**Metodología:** Spec-Driven Development (SDD) con OpenSpec

## Propósito

Establecer los principios obligatorios para el desarrollo de AgroCycle, plataforma experimental para evaluar los modelos agronómicos FAO-56 y FAO-33 en la estimación de producción de maíz en el bosque seco del sur del Ecuador.

Esta constitución complementa docs/AGENTS.md y las especificaciones OpenSpec aprobadas.

## Principio I. Desarrollo dirigido por especificaciones

Toda modificación funcional debe partir de requisitos identificables, escenarios verificables y una propuesta OpenSpec aprobada. Se mantendrá trazabilidad entre requisitos RF, RNF, casos de uso CU, diseño, tareas y pruebas. No se implementarán cambios fuera del alcance aprobado.

## Principio II. Respeto a la arquitectura existente

El sistema respetará Clean Architecture, separando dominio, aplicación, infraestructura e interfaces. Angular no contendrá reglas de negocio propias del backend. No se incorporarán tecnologías ni refactorizaciones extensas sin justificación y aprobación.

## Principio III. Seguridad y autorización por recurso

El backend verificará autenticación y autorización sobre cada parcela, finca o recurso solicitado. Los guards de Angular no sustituirán estos controles. Se validarán entradas, protegerán credenciales y evitará exponer información de otros usuarios.

## Principio IV. Integridad y trazabilidad de datos agrícolas

Se conservarán la procedencia, fecha, unidades y significado de los registros. La precipitación, el riego y otras variables no deberán confundirse. Los datos ausentes no se inventarán y las consultas no producirán modificaciones persistentes implícitas.

## Principio V. Rigor científico y reproducibilidad

FAO-56 y FAO-33 se mantendrán diferenciados, con ecuaciones, variables, supuestos y resultados verificables. Las estimaciones no se presentarán como cosechas reales. La validación científica requerirá comparación con observaciones de campo y evidencia verificable.

## Principio VI. Calidad y verificación

Cada requisito implementado deberá comprobarse mediante pruebas asociadas con sus escenarios de aceptación. Se verificarán casos normales, errores, permisos y datos faltantes. Las tareas solo se marcarán como completadas cuando exista evidencia de verificación.

## Principio VII. Control de cambios mediante Git

Los cambios serán pequeños, revisables y trazables. Antes de modificar archivos se revisará el estado del repositorio. No se sobrescribirán trabajos existentes ni se incluirán secretos o archivos generados innecesarios. Los commits deberán representar cambios identificables.

## Gobernanza

Las especificaciones OpenSpec aprobadas definirán el comportamiento esperado de cada cambio. docs/AGENTS.md conservará las reglas técnicas detalladas. Ante contradicciones entre código, documentación y especificaciones se registrará el conflicto antes de modificar el comportamiento.

Toda modificación de esta constitución deberá aprobarse y versionarse mediante Git.

## Aplicación inicial

Esta constitución se aplica inicialmente al cambio consulta-climatica-segura, correspondiente a CU-CLI-001.

El cambio cuenta con cuatro artefactos de planificación OpenSpec, seis requisitos EARS, trece escenarios y diecisiete tareas pendientes de implementación.

La validación de OpenSpec no implica que el código esté implementado o probado.
