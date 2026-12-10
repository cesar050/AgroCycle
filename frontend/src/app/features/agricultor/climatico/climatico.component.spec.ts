import { TestBed, ComponentFixture } from '@angular/core/testing';
import { of, Subject } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ClimaticoComponent } from './climatico.component';
import { ClimaticoService } from './services/climatico.service';

describe('ClimaticoComponent - consulta de solo lectura', () => {
  let fixture: ComponentFixture<ClimaticoComponent>;
  let component: ClimaticoComponent;
  let servicio: any;

  const PARCELA_1 = 'parcela-1';
  const PARCELA_2 = 'parcela-2';
  const TP_ID = 'temporada-parcela-1';

  beforeEach(async () => {
    servicio = {
      listarFincas: vi.fn().mockReturnValue(of([
        { id: 'finca-1', nombre: 'Finca de prueba' },
      ])),
      listarLotes: vi.fn().mockReturnValue(of([
        { id: 'lote-1', nombre: 'Lote de prueba' },
      ])),
      listarParcelas: vi.fn().mockReturnValue(of({
        parcelas: [
          { id: PARCELA_1, nombre: 'Parcela 1' },
          { id: PARCELA_2, nombre: 'Parcela 2' },
        ],
      })),
      listarClima: vi.fn().mockReturnValue(of({ datos: [] })),
      descargarClima: vi.fn().mockReturnValue(of({ total_descargado: 0 })),
      historialClimatico: vi.fn().mockReturnValue(of({
        datos: [],
        resumen: {},
        paginacion: null,
      })),
      forecast: vi.fn().mockReturnValue(of({ forecast: [] })),
      generarAlertas: vi.fn().mockReturnValue(of({ alertas: [] })),
      listarTemporadas: vi.fn().mockReturnValue(of({
        temporadas: [{ id: 'temporada-1', estado: 'activa' }],
      })),
      obtenerTemporada: vi.fn().mockReturnValue(of({
        parcelas: [{
          id: TP_ID,
          parcela_id: PARCELA_1,
          fecha_siembra: '2026-01-01',
          estado_fenologico: 'crecimiento_vegetativo',
        }],
      })),
      calcularBalanceHidrico: vi.fn().mockReturnValue(of({
        datos: [],
        total_alertas: 0,
      })),
      calcularEstresHidrico: vi.fn().mockReturnValue(of({
        ks_promedio: 0.9,
        dias_con_estres: 0,
        total_dias: 1,
        impacto_rendimiento_porcentaje: 0,
        interpretacion: 'Prueba',
      })),
    };

    await TestBed.configureTestingModule({
      imports: [ClimaticoComponent],
      providers: [
        { provide: ClimaticoService, useValue: servicio },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(ClimaticoComponent);
    component = fixture.componentInstance;
  });

  it('no ejecuta cálculos al cargar la pantalla', () => {
    fixture.detectChanges();

    expect(component.parcelaId()).toBe(PARCELA_1);
    expect(component.tpId()).toBe(TP_ID);

    expect(servicio.calcularBalanceHidrico).not.toHaveBeenCalled();
    expect(servicio.calcularEstresHidrico).not.toHaveBeenCalled();
  });

  it('no ejecuta cálculos al seleccionar otra parcela', () => {
    fixture.detectChanges();

    component.seleccionarParcela(PARCELA_2, 'Parcela 2');

    expect(component.parcelaId()).toBe(PARCELA_2);
    expect(servicio.calcularBalanceHidrico).not.toHaveBeenCalled();
    expect(servicio.calcularEstresHidrico).not.toHaveBeenCalled();
  });

  it('ejecuta ambos cálculos mediante una acción explícita', () => {
    fixture.detectChanges();

    component.calcularIndicadores();

    expect(servicio.calcularBalanceHidrico).toHaveBeenCalledTimes(1);
    expect(servicio.calcularEstresHidrico).toHaveBeenCalledTimes(1);

    expect(servicio.calcularBalanceHidrico).toHaveBeenCalledWith(
      TP_ID,
      expect.objectContaining({ parcela_id: PARCELA_1 }),
    );
  });

  it('mantiene deshabilitado el botón sin temporada activa', () => {
    servicio.listarTemporadas.mockReturnValue(of({ temporadas: [] }));

    fixture.detectChanges();

    expect(component.tpId()).toBe('');

    const boton = Array.from(
      fixture.nativeElement.querySelectorAll('button'),
    ).find((element: any) =>
      element.textContent?.includes('Calcular balance y estrés hídrico'),
    ) as HTMLButtonElement | undefined;

    expect(boton).toBeDefined();
    expect(boton?.disabled).toBe(true);

    component.calcularIndicadores();

    expect(servicio.calcularBalanceHidrico).not.toHaveBeenCalled();
    expect(servicio.calcularEstresHidrico).not.toHaveBeenCalled();
  });

  it('reinicia los indicadores al cambiar de parcela', () => {
    fixture.detectChanges();

    component.calcularIndicadores();

    expect(component.estres()).not.toBeNull();

    component.seleccionarParcela(PARCELA_2, 'Parcela 2');

    expect(component.balanceDatos()).toEqual([]);
    expect(component.estres()).toBeNull();
    expect(component.tpId()).toBe('');
    expect(component.totalAlertasBalance()).toBe(0);
  });

  it('descarta respuestas tardías de cálculos de otra parcela', () => {
    const balancePendiente = new Subject<any>();
    const estresPendiente = new Subject<any>();

    servicio.calcularBalanceHidrico.mockReturnValue(
      balancePendiente.asObservable(),
    );
    servicio.calcularEstresHidrico.mockReturnValue(
      estresPendiente.asObservable(),
    );

    fixture.detectChanges();

    expect(component.parcelaId()).toBe(PARCELA_1);
    expect(component.tpId()).toBe(TP_ID);

    component.calcularIndicadores();

    expect(component.cargandoBalance()).toBe(true);

    component.seleccionarParcela(PARCELA_2, 'Parcela 2');

    expect(component.balanceDatos()).toEqual([]);
    expect(component.estres()).toBeNull();

    // Simulamos respuestas que pertenecen a la parcela anterior.
    balancePendiente.next({
      datos: [{
        fecha: '2026-01-02',
        etc_mm: 4,
        et0_mm: 3,
        humedad_estimada_porcentaje: 70,
        clasificacion: 'normal',
        estado_fenologico: 'crecimiento_vegetativo',
      }],
      total_alertas: 3,
    });
    balancePendiente.complete();

    estresPendiente.next({
      ks_promedio: 0.5,
      dias_con_estres: 5,
    });
    estresPendiente.complete();

    // Ninguna respuesta antigua debe modificar la parcela actual.
    expect(component.balanceDatos()).toEqual([]);
    expect(component.estres()).toBeNull();
    expect(component.totalAlertasBalance()).toBe(0);
    expect(component.cargandoBalance()).toBe(false);
  });


  it('no descarga datos automáticamente al abrir la pantalla', () => {
    fixture.detectChanges();

    expect(servicio.descargarClima).not.toHaveBeenCalled();
  });

  it('muestra el aviso HTTP 503 y conserva los registros almacenados', () => {
    const descarga = new Subject<any>();
    servicio.descargarClima.mockReturnValue(descarga.asObservable());

    fixture.detectChanges();

    const registros = [{
      fecha: '2026-04-15',
      precipitacion_mm: 12,
      fuente: 'open-meteo',
    }];

    component.climaDatos.set(registros as any);
    component.descargarDatosHistoricos();

    expect(servicio.descargarClima).toHaveBeenCalledTimes(1);
    expect(component.descargando()).toBe(true);

    descarga.error({ status: 503 });

    expect(component.descargando()).toBe(false);
    expect(component.avisoClimatico()).toContain('Open-Meteo');
    expect(component.climaDatos()).toEqual(registros);

    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[role="alert"]')?.textContent)
      .toContain('Open-Meteo');
  });

  it('informa ausencia de registros cuando Open-Meteo devuelve 503', () => {
    const descarga = new Subject<any>();
    servicio.descargarClima.mockReturnValue(descarga.asObservable());

    fixture.detectChanges();

    component.climaDatos.set([]);
    component.descargarDatosHistoricos();
    descarga.error({ status: 503 });

    expect(component.climaDatos()).toEqual([]);
    expect(component.ultimaFechaClimatica()).toBeNull();
    expect(component.avisoClimatico()).toContain('Open-Meteo');

    fixture.detectChanges();

    const contenido = fixture.nativeElement.textContent as string;

    expect(contenido).toContain(
      'Sin datos climáticos almacenados en la consulta actual.'
    );
    expect(
      fixture.nativeElement.querySelector('[role="alert"]')?.textContent
    ).toContain('Open-Meteo');
    expect(contenido).not.toContain('Último dato climático disponible:');
  });

  it('elimina el aviso climático al seleccionar otra parcela', () => {
    const descarga = new Subject<any>();
    servicio.descargarClima.mockReturnValue(descarga.asObservable());

    fixture.detectChanges();
    component.descargarDatosHistoricos();
    descarga.error({ status: 503 });

    expect(component.avisoClimatico()).toContain('Open-Meteo');

    component.seleccionarParcela(PARCELA_2, 'Parcela 2');

    expect(component.avisoClimatico()).toBe('');
    expect(component.descargando()).toBe(false);
  });

  it('ignora errores tardíos de descarga de otra parcela', () => {
    const descarga = new Subject<any>();
    servicio.descargarClima.mockReturnValue(descarga.asObservable());

    fixture.detectChanges();
    component.descargarDatosHistoricos();

    component.seleccionarParcela(PARCELA_2, 'Parcela 2');

    descarga.error({ status: 503 });

    expect(component.parcelaId()).toBe(PARCELA_2);
    expect(component.avisoClimatico()).toBe('');
    expect(component.descargando()).toBe(false);
  });

  it('distingue los errores HTTP diferentes de 503', () => {
    const descarga = new Subject<any>();
    servicio.descargarClima.mockReturnValue(descarga.asObservable());

    fixture.detectChanges();
    component.descargarDatosHistoricos();
    descarga.error({ status: 500 });

    expect(component.avisoClimatico()).toContain(
      'No se pudo actualizar la información climática'
    );
    expect(component.avisoClimatico()).not.toContain('Open-Meteo');
  });


  it('descarta datos GET tardíos de una parcela anterior', () => {
    const climaAnterior = new Subject<any>();
    const historialAnterior = new Subject<any>();

    servicio.listarClima.mockImplementation((pid: string) =>
      pid === PARCELA_1
        ? climaAnterior.asObservable()
        : of({ datos: [{ fecha: '2026-05-10', fuente: 'manual' }] })
    );

    servicio.historialClimatico.mockImplementation((pid: string) =>
      pid === PARCELA_1
        ? historialAnterior.asObservable()
        : of({
            datos: [{ fecha: '2026-05-10', fuente: 'manual' }],
            resumen: {},
            paginacion: null,
          })
    );

    fixture.detectChanges();
    component.seleccionarParcela(PARCELA_2, 'Parcela 2');

    climaAnterior.next({
      datos: [{ fecha: '2026-01-01', fuente: 'api' }],
    });
    climaAnterior.complete();

    historialAnterior.next({
      datos: [{ fecha: '2026-01-01', fuente: 'api' }],
      resumen: {},
      paginacion: null,
    });
    historialAnterior.complete();

    expect(component.climaDatos()[0].fecha).toBe('2026-05-10');
    expect(component.historial()[0].fecha).toBe('2026-05-10');
    expect(component.ultimaFechaClimatica()).toBe('2026-05-10');
  });

  it('descarta una página antigua del historial', () => {
    const paginaUno = new Subject<any>();
    const paginaDos = new Subject<any>();

    servicio.historialClimatico.mockImplementation(
      (_pid: string, params: any) =>
        params.pagina === 1
          ? paginaUno.asObservable()
          : paginaDos.asObservable()
    );

    fixture.detectChanges();
    component.cargarHistorial(2);

    paginaDos.next({
      datos: [{ fecha: '2026-04-02', fuente: 'manual' }],
      resumen: {},
      paginacion: { total_paginas: 2 },
    });

    paginaUno.next({
      datos: [{ fecha: '2026-04-01', fuente: 'api' }],
      resumen: {},
      paginacion: { total_paginas: 2 },
    });

    expect(component.paginaActual()).toBe(2);
    expect(component.historial()[0].fecha).toBe('2026-04-02');
  });

  it('calcula la última fecha climática sin confundirla con sincronización', () => {
    fixture.detectChanges();

    component.climaDatos.set([
      { fecha: '2026-04-10', fuente: 'api' },
      { fecha: '2026-04-20', fuente: 'manual' },
      { fecha: '2026-04-15', fuente: 'api' },
    ] as any);

    expect(component.ultimaFechaClimatica()).toBe('2026-04-20');

    fixture.detectChanges();

    expect(fixture.nativeElement.textContent)
      .toContain('Último dato climático disponible:');
    expect(fixture.nativeElement.textContent)
      .toContain('2026-04-20');
  });

  it('muestra la procedencia y fecha de registro del historial', () => {
    servicio.historialClimatico.mockReturnValue(of({
      datos: [{
        fecha: '2026-04-15',
        fuente: 'manual',
        created_at: '2026-04-16T09:30:00Z',
      }],
      resumen: {},
      paginacion: null,
    }));

    fixture.detectChanges();

    const tabla = fixture.nativeElement.querySelector('table.tbl');
    expect(tabla?.textContent).toContain('Fuente');
    expect(tabla?.textContent).toContain('Registrado');
    expect(tabla?.textContent).toContain('manual');
    expect(tabla?.textContent).toMatch(/16\/04\/2026/);
  });


  it('descarta una consulta climática antigua de la misma parcela', () => {
    const primera = new Subject<any>();
    const segunda = new Subject<any>();
    let llamadas = 0;

    servicio.listarClima.mockImplementation(() => {
      llamadas++;
      return llamadas === 1
        ? primera.asObservable()
        : segunda.asObservable();
    });

    fixture.detectChanges();

    component.cargarDatos();

    segunda.next({
      datos: [{ fecha: '2026-06-20', fuente: 'manual' }],
    });

    primera.next({
      datos: [{ fecha: '2026-01-10', fuente: 'api' }],
    });

    expect(component.climaDatos()[0].fecha).toBe('2026-06-20');
    expect(component.ultimaFechaClimatica()).toBe('2026-06-20');
  });

  it('impide dos descargas simultáneas para la misma parcela', () => {
    const descarga = new Subject<any>();
    servicio.descargarClima.mockReturnValue(descarga.asObservable());

    fixture.detectChanges();

    component.descargarDatosHistoricos();
    component.descargarDatosHistoricos();

    expect(servicio.descargarClima).toHaveBeenCalledTimes(1);
    expect(component.descargando()).toBe(true);

    descarga.next({ total_descargado: 1 });
    descarga.complete();

    expect(component.descargando()).toBe(false);
  });

});
