"""
Caso de uso: Consultar datos climaticos almacenados de una parcela.
Verifica existencia o propiedad segun el rol antes de acceder a los registros.
"""
from datetime import date
from typing import List, Optional

from app.domain.entities.dato_climatico import DatoClimatico
from app.domain.exceptions import ParcelaNoEncontradaError
from app.domain.repositories.i_dato_climatico_repository import IDatoClimaticoRepository
from app.domain.repositories.i_parcela_repository import IParcelaRepository


ROL_ADMINISTRADOR = 1
ROL_AGRICULTOR = 2


class ConsultarClimaUseCase:

    def __init__(
        self,
        dato_climatico_repository: IDatoClimaticoRepository,
        parcela_repository: IParcelaRepository
    ):
        self.repo = dato_climatico_repository
        self.parcela_repo = parcela_repository

    def ejecutar(
        self,
        parcela_id: str,
        rol_id: int,
        fecha_inicio: date,
        fecha_fin: date,
        agricultor_id: Optional[str] = None
    ) -> List[DatoClimatico]:
        """Autoriza por rol y retorna los registros del rango indicado."""
        if rol_id == ROL_ADMINISTRADOR:
            parcela = self.parcela_repo.buscar_por_id(parcela_id)
            if not parcela:
                raise ParcelaNoEncontradaError("Parcela no encontrada")
        elif rol_id == ROL_AGRICULTOR:
            if not agricultor_id:
                raise PermissionError("El usuario no tiene perfil de agricultor")
            if not self.parcela_repo.pertenece_a_agricultor(
                parcela_id, agricultor_id
            ):
                raise PermissionError("No tienes permiso sobre esta parcela")
        else:
            raise PermissionError(
                "El rol no tiene permiso para consultar datos climaticos"
            )

        return self.repo.listar_por_parcela_y_rango(
            parcela_id, fecha_inicio, fecha_fin
        )
