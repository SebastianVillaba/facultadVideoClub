# Archivo: Video-club/crud_alquiler.py
from sqlalchemy.orm import Session
from sqlalchemy import insert, select, update
from datetime import date, timedelta
from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy.orm import Session

import models
import schemas
from routes.caja_rutas import _concepto_id # Reutilizamos la función de caja

# Función auxiliar 
def calcular_precio_y_fecha(db: Session, unidad: models.Unidad):
    pelicula = unidad.pelicula
    params = pelicula.tipo_pelicula
    if not params or not params.precio_dia or not params.tiempo_prestamo:
        raise Exception("La película no tiene parámetros de alquiler definidos (precio/tiempo).")
    
    dias_prestamo = params.tiempo_prestamo
    precio_total = Decimal(str(params.precio_dia)) * Decimal(dias_prestamo)
    fecha_limite = date.today() + timedelta(days=dias_prestamo)
    
    return precio_total, fecha_limite, dias_prestamo

def registrar_nuevo_alquiler(db: Session, alquiler_data: schemas.AlquilerCreate):
    
    # --- 1. Validaciones ---
    cliente = db.get(models.Cliente, alquiler_data.id_cliente)
    if not cliente or not cliente.ACTIVO:
        raise HTTPException(status_code=404, detail="Cliente no encontrado o inactivo.")

    funcionario = db.get(models.Funcionario, alquiler_data.id_funcionario)
    if not funcionario:
        raise HTTPException(status_code=404, detail="Funcionario no encontrado.")

    caja = db.get(models.Caja, alquiler_data.id_caja_abierta)
    if not caja or caja.estado_caja != 1:
        raise HTTPException(status_code=400, detail="La caja seleccionada no está abierta.")

    unidad = db.get(models.Unidad, alquiler_data.id_unidad)
    if not unidad or not unidad.estado or unidad.estado.nombre_estado.strip().lower() != 'disponible':
        raise HTTPException(status_code=400, detail="Unidad no disponible para alquilar.")

    id_concepto_alquiler = _concepto_id(db, "Alquiler", "INGRESO")
    if not id_concepto_alquiler:
        raise HTTPException(status_code=500, detail="Concepto 'Alquiler' (INGRESO) no encontrado en la BD.")

    # --- 2. Cálculos ---
    try:
        precio, fecha_limite, dias = calcular_precio_y_fecha(db, unidad)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    # --- 3. Crear el Alquiler (Transacción) ---
    try:
        # a. Crear el Alquiler
        nuevo_alquiler = models.Alquiler(
            id_cliente=cliente.ID_CLIENTE,
            id_funcionario=funcionario.ID_FUNCIONARIO,
            fecha_inicio=date.today(),
            estado_alquiler="Activo",
            monto_total_pagado=precio
        )
        db.add(nuevo_alquiler)
        
        # b. Generar el movimiento en Caja
        movimiento = models.MovimientoCaja(
            id_caja=caja.id_caja,
            id_concepto_movimiento=id_concepto_alquiler,
            monto=precio,
            destino=f"Alquiler Peli ID: {unidad.id_pelicula} / Cliente: {cliente.ID_CLIENTE}",
            medio_pago="EFECTIVO" 
        )
        db.add(movimiento)
        
        # c. Actualizar saldo y estado de unidad
        caja.saldo_final = (caja.saldo_final or caja.saldo_inicio) + precio
        id_estado_alquilada = db.query(models.EstadoUnidad).filter(models.EstadoUnidad.nombre_estado == 'Alquilada').first().id_estado_unidad
        unidad.id_estado_unidad = id_estado_alquilada
        
        # d. Forzar IDs y vincular movimiento
        db.flush() 
        nuevo_alquiler.id_movimiento_caja = movimiento.id_movimiento

        # e. Vincular la Unidad al Alquiler usando la tabla de asociación
        stmt = insert(models.alquiler_unidad_association).values(
            alquileres_ID_ALQUILER=nuevo_alquiler.id_alquiler,
            unidades_ID_UNIDAD=unidad.id_unidad,
            FECHA_ESPERADA=fecha_limite,
            MULTA=0.0,
            ID_CAJA=alquiler_data.id_caja_abierta
        )
        db.execute(stmt)
        
        db.commit()
        db.refresh(nuevo_alquiler)
        return nuevo_alquiler
        
    except Exception as e:
        db.rollback()
        print(f"Error en transacción de alquiler: {e}")
        raise HTTPException(status_code=500, detail="Error interno al guardar el alquiler.")
    

def registrar_devolucion(db: Session, devolucion_data: schemas.DevolucionCreate):
    
    # --- 1. Validaciones ---
    caja = db.get(models.Caja, devolucion_data.id_caja_abierta)
    if not caja or caja.estado_caja != 1:
        raise HTTPException(status_code=400, detail="La caja seleccionada no está abierta.")

    unidad = db.get(models.Unidad, devolucion_data.id_unidad)
    if not unidad:
        raise HTTPException(status_code=404, detail="Unidad no encontrada.")

    id_estado_disponible = db.query(models.EstadoUnidad).filter(models.EstadoUnidad.nombre_estado.ilike('disponible')).first().id_estado_unidad
    id_estado_alquilada = db.query(models.EstadoUnidad).filter(models.EstadoUnidad.nombre_estado.ilike('alquilada')).first().id_estado_unidad

    if unidad.id_estado_unidad == id_estado_disponible:
        raise HTTPException(status_code=400, detail="Esta unidad ya figura como 'Disponible'.")
    
    if unidad.id_estado_unidad != id_estado_alquilada:
         raise HTTPException(status_code=400, detail="Esta unidad no figura como 'Alquilada' (ej. está 'Dañada' o 'Perdida').")

    # --- 2. Encontrar el Alquiler Activo ---
    # Buscamos en la tabla de asociación la entrada de esta unidad que pertenezca a un alquiler "Activo"
    stmt = (
        select(models.alquiler_unidad_association.c.alquileres_ID_ALQUILER, models.alquiler_unidad_association.c.FECHA_ESPERADA)
        .join(models.Alquiler, models.alquiler_unidad_association.c.alquileres_ID_ALQUILER == models.Alquiler.id_alquiler)
        .where(
            models.alquiler_unidad_association.c.unidades_ID_UNIDAD == devolucion_data.id_unidad,
            models.Alquiler.estado_alquiler == "Activo"
        )
        .order_by(models.Alquiler.fecha_inicio.desc())
        .limit(1)
    )
    alquiler_info = db.execute(stmt).first()
    
    if not alquiler_info:
        raise HTTPException(status_code=404, detail="No se encontró un alquiler activo para esta unidad.")

    alquiler_id, fecha_esperada = alquiler_info
    alquiler = db.get(models.Alquiler, alquiler_id)

    # --- 3. Calcular Multas ---
    multa_total = Decimal(0.0)
    dias_retraso = (date.today() - fecha_esperada).days
    
    # Obtenemos los parámetros de multa (¡aquí puedes mejorarlo!)
    params_alquiler = unidad.pelicula.tipo_pelicula
    multa_por_dia = Decimal(str(params_alquiler.multa_retraso or 0.0))
    multa_por_danio = Decimal(str(params_alquiler.multa_danio or 0.0))

    # a. Multa por retraso
    if dias_retraso > 0 and multa_por_dia > 0:
        multa_total += (Decimal(dias_retraso) * multa_por_dia)
        
    # b. Multa por daño/pérdida
    if devolucion_data.id_estado_unidad_devuelta != id_estado_disponible:
        multa_total += multa_por_danio
        
    # --- 4. Transacción de Devolución ---
    try:
        # a. Si hay multa, registrar el cobro en caja
        if multa_total > 0:
            id_concepto_multa = _concepto_id(db, "Multa", "INGRESO")
            if not id_concepto_multa:
                raise HTTPException(status_code=500, detail="Concepto 'Multa' (INGRESO) no encontrado.")
            
            mov_multa = models.MovimientoCaja(
                id_caja=caja.id_caja,
                id_concepto_movimiento=id_concepto_multa,
                monto=multa_total,
                destino=f"Multa Alquiler ID: {alquiler_id} (Días: {dias_retraso}, Daño: {devolucion_data.id_estado_unidad_devuelta != id_estado_disponible})",
                medio_pago="EFECTIVO"
            )
            db.add(mov_multa)
            caja.saldo_final = (caja.saldo_final or caja.saldo_inicio) + multa_total

        # b. Actualizar el estado de la Unidad
        unidad.id_estado_unidad = devolucion_data.id_estado_unidad_devuelta
        if devolucion_data.observaciones:
            unidad.observaciones = devolucion_data.observaciones

        # c. Actualizar el Alquiler
        alquiler.estado_alquiler = "Devuelto"

        # d. Actualizar la tabla de asociación
        stmt_update_assoc = (
            update(models.alquiler_unidad_association)
            .where(models.alquiler_unidad_association.c.alquileres_ID_ALQUILER == alquiler_id)
            .where(models.alquiler_unidad_association.c.unidades_ID_UNIDAD == unidad.id_unidad)
            .values(
                FECHA_DEVOLUCION=date.today(),
                MULTA=multa_total
            )
        )
        db.execute(stmt_update_assoc)
        
        db.commit()
        return {"alquiler": alquiler, "multa_cobrada": float(multa_total)}

    except Exception as e:
        db.rollback()
        print(f"Error en transacción de devolución: {e}")
        raise HTTPException(status_code=500, detail="Error interno al guardar la devolución.")