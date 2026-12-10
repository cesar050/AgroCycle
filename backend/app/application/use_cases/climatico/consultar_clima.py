"""
Caso de uso: Consultar datos climaticos almacenados de una parcela.
Verifica existencia o propiedad segun el rol antes de acceder a los registros.
"""
from datetime import date
from typing import List, Optional
from uuid import UUID

from app.domain.entities.dato_climatico import DatoClimatico
from app.domain.exceptions import ParcelaNoEncontradaError
from app.domain.repositories.i_dato_climatico_repository import IDatoClimaticoRepository
from app.domain.repositories.i_parcela_repository import IParcelaRepository
from app.domain.repositories.i_temporada_parcela_repository import ITemporadaParcelaRepository
from app.domain.repositories.i_temporada_repository import ITemporadaRepository


ROL_ADMINISTRADOR = 1
ROL_AGRICULTOR = 2


class ConsultarClimaUseCase:

    def __init__(
        self,
        dato_climatico_repository: IDatoClimaticoRepository,
        parcela_repository: IParcelaRepository,
        temporada_parcela_repository: ITemporadaParcelaRepository,
        temporada_repository: ITemporadaRepository
    ):
        self.repo = dato_climatico_repository
        self.parcela_repo = parcela_repository
        self.temporada_parcela_repo = temporada_parcela_repository
        self.temporada_repo = temporada_repository

    def ejecutar(
        self,
        parcela_id: str,
        rol_id: int,
        fecha_inicio: date,
        fecha_fin: date,
        agricultor_id: Optional[str] = None,
        temporada_id: Optional[str] = None
    ) -> List[DatoClimatico]:
        """Valida el rango, autoriza por rol y retorna los registros."""
        if fecha_inicio > fecha_fin:
            raise ValueError(
                "fecha_inicio debe ser anterior o igual a fecha_fin"
            )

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

        if temporada_id is not None:
            return self._listar_por_temporada(
                parcela_id, temporada_id, fecha_inicio, fecha_fin
            )

        return self.repo.listar_por_parcela_y_rango(
            parcela_id, fecha_inicio, fecha_fin
        )

    def _listar_por_temporada(
        self,
        parcela_id: str,
        temporada_id: str,
        fecha_inicio: date,
        fecha_fin: date
    ) -> List[DatoClimatico]:
        try:
            temporada_id_validado = str(UUID(temporada_id))
        except (ValueError, TypeError, AttributeError):
            raise ValueError("temporada_id debe ser un UUID válido") from None

        if not self.temporada_parcela_repo.existe_parcela_en_temporada(
            parcela_id, temporada_id_validado
        ):
            raise ValueError(
                "La parcela no está vinculada activamente a la temporada indicada"
            )

        temporada = self.temporada_repo.buscar_por_id(temporada_id_validado)
        if not temporada:
            raise ValueError("Temporada no encontrada")

        inicio_efectivo = max(fecha_inicio, temporada.fecha_inicio)
        fin_temporada = (
            temporada.fecha_fin_real or temporada.fecha_fin_estimada
        )
        fin_efectivo = (
            min(fecha_fin, fin_temporada) if fin_temporada else fecha_fin
        )

        if inicio_efectivo > fin_efectivo:
            return []

        return self.repo.listar_por_parcela_y_rango(
            parcela_id, inicio_efectivo, fin_efectivo
        )
