from pydantic import BaseModel
from typing import Optional, List
from datetime import date

# --- Esquemas para Catálogos ---
class GeneroBase(BaseModel):
    nombre_genero: str

class GeneroCreate(GeneroBase): pass

class Genero(GeneroBase):
    id_genero: int
    class Config:
        from_attributes = True

# --- Director ---
class DirectorBase(BaseModel):
    nombre_director: str
class DirectorCreate(DirectorBase): pass
class Director(DirectorBase):
    id_director: int
    class Config:
        from_attributes = True

# --- Actor ---
class ActorBase(BaseModel):
    nombre_actor: str
class ActorCreate(ActorBase): pass
class Actor(ActorBase):
    id_actor: int
    class Config:
        from_attributes = True

# --- Idioma ---
class IdiomaBase(BaseModel):
    idioma: str
class IdiomaCreate(IdiomaBase): pass
class Idioma(IdiomaBase):
    id_idioma: int
    class Config:
        from_attributes = True

# --- Clasificación ---
class ClasificacionBase(BaseModel):
    nombre_clasificacion: str
class ClasificacionCreate(ClasificacionBase): pass
class Clasificacion(ClasificacionBase):
    id_clasificacion: int
    class Config:
        from_attributes = True

# --- Estado de Unidad ---
class EstadoUnidadBase(BaseModel):
    nombre_estado: str
class EstadoUnidadCreate(EstadoUnidadBase): pass
class EstadoUnidad(EstadoUnidadBase):
    id_estado_unidad: int
    class Config:
        from_attributes = True

# --- Tipo Película ---
class TipoPeliculaBase(BaseModel):
    tipo_pelicula: str
    precio_dia: Optional[float] = None
    tiempo_prestamo: Optional[int] = None
    multa_retraso: Optional[float] = None
    multa_danio: Optional[float] = None
class TipoPeliculaCreate(TipoPeliculaBase): pass
class TipoPelicula(TipoPeliculaBase):
    id_tipo_pelicula: int
    class Config:
        from_attributes = True

# --- Película ---
class PeliculaBase(BaseModel):
    titulo: str 
    duracion: Optional[int] = None 
    subtitulos: Optional[bool] = False 
    unidades_totales: Optional[int] = 0 
    anio: Optional[int] = None 
    id_clasificacion: int 
    id_genero: int 
    id_director: int 
    id_idioma: int 
    id_tipo_pelicula: int
    portada_url: Optional[str] = None
    trama: Optional[str] = None
    actores: Optional[List[int]] = [] # Acepta lista de IDs de actores

class PeliculaCreate(PeliculaBase):
    pass

class Pelicula(PeliculaBase):
    id_pelicula: int 
    genero: Genero 
    director: Director
    clasificacion: Clasificacion
    idioma: Idioma
    tipo_pelicula: TipoPelicula
    actores: List[Actor] = [] # Devuelve lista de objetos Actor
    
    class Config:
        from_attributes = True

class PeliculaUpdate(PeliculaBase):
    pass

# --- Unidad Física ---
class UnidadBase(BaseModel):
    id_pelicula: int 
    id_estado_unidad: int 
    observaciones: Optional[str] = None 
class UnidadCreate(UnidadBase): pass

class Unidad(UnidadBase):
    id_unidad: int 
    estado: Optional[EstadoUnidad] = None 
    class Config:
        from_attributes = True

# --- Esquemas para módulos específicos ---
class UnidadEstadoUpdate(BaseModel):
    id_estado_unidad: int 
    observaciones: Optional[str] = None 

class PeliculaBajaCreate(BaseModel):
    motivo: str
    usuario_responsable: str # Un simple campo de texto

class ClienteBase(BaseModel):
    id_cliente: int
    nombre: str
    apellido: str
    email: Optional[str] = None
    telefono: Optional[str] = None
    
    class Config:
        from_attributes = True

# --- ALQULER ---
class AlquilerCreate(BaseModel):
    id_cliente: int
    id_funcionario: int
    id_unidad: int # Por simplicidad, empezamos alquilando 1 unidad
    id_caja_abierta: int # Necesitamos saber en qué caja registrar el cobro

class AlquilerRead(BaseModel):
    id_alquiler: int
    id_cliente: int
    id_funcionario: int
    fecha_inicio: date
    estado_alquiler: str
    monto_total_pagado: Optional[float] = None
    cliente: ClienteBase 
    
    class Config:
        from_attributes = True
        
class DevolucionCreate(BaseModel):
    id_unidad: int
    id_caja_abierta: int
    id_estado_unidad_devuelta: int # Ej: 1 (Disponible), 3 (Dañada), 4 (Perdida)
    observaciones: Optional[str] = None