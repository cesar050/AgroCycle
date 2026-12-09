# Spec Delta

## Purpose

Definir el comportamiento verificable de la consulta de información climática de parcelas agrícolas en AgroCycle, garantizando autorización por recurso, coherencia temporal, integridad de los datos y comunicación de su disponibilidad y procedencia.

## ADDED Requirements

### Requirement: Autorización de consulta por parcela

El sistema SHALL permitir la consulta de información climática únicamente cuando el usuario esté autenticado y tenga autorización para acceder a la parcela solicitada.

#### Scenario: Consulta de parcela autorizada
- **GIVEN** un agricultor autenticado con acceso a una parcela registrada.
- **WHEN** solicita consultar sus datos climáticos.
- **THEN** el sistema devuelve únicamente los registros correspondientes a esa parcela y al periodo solicitado.

#### Scenario: Consulta de parcela ajena
- **GIVEN** un agricultor autenticado sin autorización sobre una parcela.
- **WHEN** solicita sus datos climáticos.
- **THEN** el sistema rechaza la consulta sin revelar información climática de dicha parcela.

#### Scenario: Consulta sin autenticación
- **WHEN** un usuario sin autenticación válida solicita datos climáticos.
- **THEN** el sistema rechaza la solicitud y no devuelve registros.

### Requirement: Filtrado temporal de datos climáticos

El sistema SHALL permitir consultar registros climáticos por parcela y rango de fechas válido, sin incluir información fuera del periodo solicitado.

#### Scenario: Consulta con fechas válidas
- **GIVEN** una parcela autorizada con registros climáticos almacenados.
- **WHEN** el usuario consulta un rango de fechas válido.
- **THEN** el sistema devuelve únicamente los registros comprendidos en dicho rango.

#### Scenario: Consulta con rango de fechas inválido
- **WHEN** el usuario solicita una fecha inicial posterior a la fecha final.
- **THEN** el sistema rechaza el rango e informa que debe corregirse.

### Requirement: Coherencia entre parcela y temporada agrícola

El sistema SHALL comprobar la relación entre parcela y temporada cuando se solicite una consulta climática asociada a una temporada específica.

#### Scenario: Temporada vinculada a la parcela
- **GIVEN** una temporada agrícola vinculada a una parcela autorizada.
- **WHEN** el usuario consulta los datos climáticos de esa parcela para dicha temporada.
- **THEN** el sistema presenta los registros correspondientes al periodo definido para la temporada.

#### Scenario: Temporada no vinculada a la parcela
- **GIVEN** una temporada agrícola que no está vinculada a la parcela solicitada.
- **WHEN** el usuario solicita sus datos climáticos.
- **THEN** el sistema rechaza la asociación y no mezcla registros de otras parcelas o temporadas.

### Requirement: Manejo de parcelas inexistentes y ausencia de registros

El sistema SHALL distinguir entre una parcela inexistente y una consulta autorizada sin registros climáticos disponibles.

#### Scenario: Parcela inexistente
- **WHEN** el usuario consulta un identificador de parcela que no existe.
- **THEN** el sistema informa que el recurso solicitado no está disponible, sin revelar información de otros recursos.

#### Scenario: Periodo sin registros
- **GIVEN** una parcela autorizada sin datos climáticos almacenados en el periodo solicitado.
- **WHEN** el usuario consulta dicho periodo.
- **THEN** el sistema devuelve un resultado vacío e informa que no existen registros disponibles.

### Requirement: Consulta sin modificaciones implícitas

El sistema SHALL garantizar que la operación de consulta climática no modifique registros persistidos ni active cálculos que produzcan modificaciones sin una acción explícita del usuario.

#### Scenario: Consulta de datos existentes
- **GIVEN** una parcela con información climática almacenada.
- **WHEN** el usuario abre la consulta climática.
- **THEN** el sistema muestra la información disponible sin alterar los registros ni iniciar operaciones persistentes implícitas.

### Requirement: Disponibilidad y procedencia de información climática

El sistema SHALL identificar la procedencia y vigencia de los datos climáticos presentados y permitir consultar información previamente almacenada cuando el servicio meteorológico externo no esté disponible.

#### Scenario: Consulta con datos almacenados
- **GIVEN** registros climáticos disponibles en el sistema.
- **WHEN** el usuario consulta esos registros.
- **THEN** el sistema presenta sus valores junto con la fuente y fecha correspondientes.

#### Scenario: Servicio meteorológico no disponible
- **GIVEN** una indisponibilidad del servicio meteorológico externo y registros históricos almacenados.
- **WHEN** el usuario consulta la información climática disponible.
- **THEN** el sistema presenta los registros almacenados e informa que no se pudieron actualizar desde el servicio externo.

#### Scenario: Datos climáticos ausentes
- **GIVEN** una parcela sin registros almacenados y un servicio meteorológico no disponible.
- **WHEN** el usuario solicita información climática.
- **THEN** el sistema informa que no hay datos disponibles y no presenta valores inventados.
