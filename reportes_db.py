import os
import datetime as dt
from typing import Optional
from fastapi import HTTPException

# 1. Importamos el 'engine' desde tu database.py existente
from database import engine as motor

# 2. Copiamos y pegamos la lógica de 'db.py' del módulo de reportes
URL_POR_DEFECTO = "mysql+pymysql://root:@127.0.0.1:3306/proyecto_video_club"
CADENA_CONEXION = os.getenv("DATABASE_URL", URL_POR_DEFECTO)

def _parsear_fecha(s: Optional[str]) -> Optional[dt.date]:
    if not s:
        return None
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Fecha inválida: {s} (usa AAAA-MM-DD)")

def filtro_fechas(desde: Optional[str], hasta: Optional[str]) -> dict:
    return {"d1": _parsear_fecha(desde), "d2": _parsear_fecha(hasta)}

# 3. Copiamos y pegamos el mapeo de columnas de 'db.py'
#    Esto es CLAVE, ya que traduce los reportes a tu esquema de BD.
COL = {
    "clientes": {"tbl": "clientes", "id": "ID_CLIENTE", "nombre": "NOMBRE", "apellido": "APELLIDO"},
    "funcionarios": {"tbl": "funcionarios", "id": "ID_FUNCIONARIO"},
    "alquileres": {"tbl": "alquileres", "id": "ID_ALQUILER", "cliente": "ID_CLIENTE", "func": "ID_FUNCIONARIO",
                   "fecha": "FECHA_INICIO", "estado": "ESTADO_ALQUILER", "monto": "MONTO_PAGADO"},
    "unidades": {"tbl": "unidades", "id": "ID_UNIDAD", "pelicula": "ID_PELICULA", "estado_id": "ID_ESTADO_UNIDAD"},
    "alquiler_uni": {"tbl": "alquileres_unidades", "alq": "alquileres_ID_ALQUILER", "uni": "unidades_ID_UNIDAD",
                     "multa": "MULTA", "multa_pagada": "MULTA_PAGADA", "multa_exon": "MULTA_EXONERADA"},
    "peliculas": {"tbl": "peliculas", "id": "ID_PELICULA", "titulo": "TITULO",
                  "clas": "ID_CLASIFICACION", "genero": "ID_GENERO", "idioma": "ID_IDIOMA", "tipo": "ID_TIPO_PELICULA"},
    "estado_unidad": {"tbl": "estado_unidad", "id": "ID_ESTADO_UNIDAD", "nombre": "NOMBRE_ESTADO"},
    "genero": {"tbl": "genero", "id": "ID_GENERO", "nombre": "NOMBRE_GENERO"},
    "clasificacion": {"tbl": "clasificacion", "id": "ID_CLASIFICACION", "nombre": "NOMBRE_CLASIFICACION"},
    "tipo_pelicula": {"tbl": "tipo_pelicula", "id": "ID_TIPO_PELICULA", "nombre": "TIPO_PELICULA"},
}