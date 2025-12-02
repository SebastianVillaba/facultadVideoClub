from sqlalchemy import Column, Integer, String, Float, Boolean, Date, ForeignKey, DECIMAL, Table, TEXT, Numeric, SmallInteger, func, TIMESTAMP
from sqlalchemy.dialects.mysql import YEAR
from sqlalchemy.orm import relationship
from database import Base

# SQLModel imports
from typing import Optional, List
from datetime import date

# --- TABLA DE ASOCIACIÓN M:M (PELICULA <-> ACTOR) ---
pelicula_actor_association = Table('pelicula_actor', Base.metadata,
    Column('pelicula_id', Integer, ForeignKey('peliculas.ID_PELICULA'), primary_key=True),
    Column('actor_id', Integer, ForeignKey('actor.ID_ACTOR'), primary_key=True)
)

# --- TABLA DE ASOCIACIÓN M:M (ALQUILER <-> UNIDAD) ---
alquiler_unidad_association = Table('alquileres_unidades', Base.metadata,
    Column('alquileres_ID_ALQUILER', Integer, ForeignKey('alquileres.ID_ALQUILER'), primary_key=True),
    Column('unidades_ID_UNIDAD', Integer, ForeignKey('unidades.ID_UNIDAD'), primary_key=True),
    Column('FECHA_DEVOLUCION', Date, nullable=True),
    Column('FECHA_ESPERADA', Date, nullable=False),
    Column('MULTA', DECIMAL(12, 2), nullable=True, default=0.0),
    Column('ID_CAJA', Integer, ForeignKey('caja.ID_CAJA'), nullable=False)
)


# --- Tablas de Catálogo (Dimensiones) ---
class Clasificacion(Base):
    __tablename__ = "clasificacion"
    id_clasificacion = Column("ID_CLASIFICACION", Integer, primary_key=True, index=True) 
    nombre_clasificacion = Column("NOMBRE_CLASIFICACION", String(45), nullable=False) 

class Genero(Base):
    __tablename__ = "genero"
    id_genero = Column("ID_GENERO", Integer, primary_key=True, index=True) 
    nombre_genero = Column("NOMBRE_GENERO", String(45), nullable=False) 

class Director(Base):
    __tablename__ = "director"
    id_director = Column("ID_DIRECTOR", Integer, primary_key=True, index=True) 
    nombre_director = Column("NOMBRE_DIRECTOR", String(100), nullable=False) 

class Actor(Base):
    __tablename__ = "actor"
    id_actor = Column("ID_ACTOR", Integer, primary_key=True, index=True) 
    nombre_actor = Column("NOMBRE_ACTOR", String(100), nullable=False)
    
    # Relación M:M con Pelicula
    peliculas = relationship(
        "Pelicula",
        secondary=pelicula_actor_association,
        back_populates="actores"
    )

class Idioma(Base):
    __tablename__ = "idioma"
    id_idioma = Column("ID_IDIOMA", Integer, primary_key=True, index=True) 
    idioma = Column("IDIOMA", String(45), nullable=False) 

class EstadoUnidad(Base):
    __tablename__ = "estado_unidad"
    id_estado_unidad = Column("ID_ESTADO_UNIDAD", Integer, primary_key=True, index=True) 
    nombre_estado = Column("NOMBRE_ESTADO", String(45)) 

class TipoPelicula(Base):
    __tablename__ = "tipo_pelicula" 
    id_tipo_pelicula = Column("ID_TIPO_PELICULA", Integer, primary_key=True, index=True) 
    tipo_pelicula = Column("TIPO_PELICULA", String(45), nullable=False) 
    precio_dia = Column("PRECIO_DIA", DECIMAL(12, 2)) 
    tiempo_prestamo = Column("TIEMPO_PRESTAMO", Integer) 
    multa_retraso = Column("MULTA_RETRASO", Float) 
    multa_danio = Column("MULTA_DAÑO", DECIMAL(12, 2))

# --- Tablas Principales ---
class Pelicula(Base):
    __tablename__ = "peliculas" 
    
    id_pelicula = Column("ID_PELICULA", Integer, primary_key=True, index=True) 
    titulo = Column("TITULO", String(100), nullable=False, index=True) 
    duracion = Column("DURACION", Integer)
    subtitulos = Column("SUBTITULOS", Boolean, default=False) 
    unidades_totales = Column("UNIDADES", Integer) 
    anio = Column("ANIO", YEAR) 
    portada_url = Column("PORTADA_URL", TEXT, nullable=True)
    trama = Column("TRAMA", String(1000), nullable=True)
    activo = Column("ACTIVO", Boolean, default=True, nullable=False) # Para Baja Lógica

    # --- Llaves Foráneas ---
    id_clasificacion = Column("ID_CLASIFICACION", Integer, ForeignKey("clasificacion.ID_CLASIFICACION"))    
    id_genero = Column("ID_GENERO", Integer, ForeignKey("genero.ID_GENERO")) 
    id_director = Column("ID_DIRECTOR", Integer, ForeignKey("director.ID_DIRECTOR")) 
    id_idioma = Column("ID_IDIOMA", Integer, ForeignKey("idioma.ID_IDIOMA")) 
    id_tipo_pelicula = Column("ID_TIPO_PELICULA", Integer, ForeignKey("tipo_pelicula.ID_TIPO_PELICULA")) 

    # --- Relaciones (para que SQLAlchemy las 'entienda') ---
    clasificacion = relationship("Clasificacion")
    genero = relationship("Genero")
    director = relationship("Director")
    idioma = relationship("Idioma")
    tipo_pelicula = relationship("TipoPelicula")
    unidades_fisicas = relationship("Unidad", back_populates="pelicula")
    
    actores = relationship(
        "Actor",
        secondary=pelicula_actor_association,
        back_populates="peliculas"
    )

class Unidad(Base):
    __tablename__ = "unidades" 
    
    id_unidad = Column("ID_UNIDAD", Integer, primary_key=True, index=True) 
    observaciones = Column("OBSERVACIONES", String(100)) 
    
    # --- Llaves Foráneas ---
    id_pelicula = Column("ID_PELICULA", Integer, ForeignKey("peliculas.ID_PELICULA")) 
    id_estado_unidad = Column("ID_ESTADO_UNIDAD", Integer, ForeignKey("estado_unidad.ID_ESTADO_UNIDAD")) 
    
    # --- Relaciones ---
    pelicula = relationship("Pelicula", back_populates="unidades_fisicas")
    estado = relationship("EstadoUnidad")
    alquileres = relationship(
        "Alquiler",
        secondary=alquiler_unidad_association,
        back_populates="unidades"
    )

class LogBaja(Base):
    __tablename__ = "log_baja"
    id_log = Column("ID_LOG", Integer, primary_key=True, index=True)
    id_pelicula = Column("ID_PELICULA", Integer, ForeignKey("peliculas.ID_PELICULA"))
    fecha_baja = Column("FECHA_BAJA", Date, nullable=False)
    motivo = Column("MOTIVO", String(255))
    usuario_responsable = Column("USUARIO_RESPONSABLE", String(100))
    
    pelicula = relationship("Pelicula")


# -- TABLAS PARA FUNCIONARIOS / USUARIOS DEL SISTEMA -- #
class RolUsuario(Base): 
    __tablename__ = "rol_usuario"
    ID_ROL = Column(Integer, primary_key=True, index=True)
    NOMBRE_ROL = Column(String(45), nullable=False)
    
    usuarios = relationship("Usuario", back_populates="rol")
    
    # CORREGIDO: Asegúrate de que back_populates sea "rol" (para coincidir con Funcionario)
    funcionarios = relationship("Funcionario", back_populates="rol")

class TipoDocumento(Base):
    __tablename__ = "tipo_documento"
    ID_TIPO_DOCUMENTO = Column(Integer, primary_key=True, index=True)
    NOMBRE_DOCUMENTO = Column(String(45), nullable=True)
    
    # Esta es la ÚNICA relación que debe tener esta clase
    funcionarios = relationship("Funcionario", back_populates="tipo_documento")

class Usuario(Base):
    __tablename__ = "usuarios"
    ID_USUARIO = Column(Integer, primary_key=True, index=True)
    NOMBRE_USUARIO = Column(String(45), nullable=True)
    CONTRASENA_USUARIO = Column(String(255))
    ID_ROL = Column(Integer, ForeignKey("rol_usuario.ID_ROL"), nullable=False)
    ID_FUNCIONARIO = Column(Integer, ForeignKey("funcionarios.ID_FUNCIONARIO", ondelete="SET NULL", onupdate="CASCADE"), nullable=True, unique=True)
    
    rol = relationship("RolUsuario", back_populates="usuarios")
    funcionario = relationship("Funcionario", back_populates="usuario")

class Cliente(Base):
    __tablename__ = "clientes"
    ID_CLIENTE = Column(Integer, primary_key=True, index=True) 
    NOMBRE = Column(String(100), nullable=False)
    APELLIDO = Column(String(100), nullable=False)
    DIRECCION = Column(String(150))
    TELEFONO = Column(String(30))
    EMAIL = Column(String(100), unique=True, nullable=True, index=True)
    FECHA_ALTA = Column(Date)
    ACTIVO = Column(Boolean, default=True) 
    # Relación con UsuarioVinculado
    usuarios_vinculados = relationship("UsuarioVinculado", back_populates="cliente", cascade="all, delete-orphan")

class UsuarioVinculado(Base):
    __tablename__ = "usuarios_vinculados"
    ID_VINCULO = Column(Integer, primary_key=True, index=True) 
    NOMBRE = Column(String(45), nullable=False)
    APELLIDO = Column(String(45), nullable=False)
    PARENTESCO = Column(String(45), nullable=False)
    ID_CLIENTE = Column(Integer, ForeignKey("clientes.ID_CLIENTE"), nullable=False)
    # La relación debe apuntar a la clase "Cliente"
    cliente = relationship("Cliente", back_populates="usuarios_vinculados")


class Funcionario(Base):
    __tablename__ = "funcionarios"
    ID_FUNCIONARIO = Column(Integer, primary_key=True, index=True)
    NOMBRE = Column(String(45), nullable=False)
    APELLIDO = Column(String(45))
    NUMERO_DOCUMENTO = Column(String(45))    
    ID_TIPO_DOCUMENTO = Column(Integer, ForeignKey("tipo_documento.ID_TIPO_DOCUMENTO"), nullable=False)
    ID_ROL = Column("ID_ROL", Integer, ForeignKey("rol_usuario.ID_ROL"), nullable=True)
    # --- Relaciones ---
    tipo_documento = relationship("TipoDocumento", back_populates="funcionarios")
    usuario = relationship("Usuario", back_populates="funcionario", uselist=False)
    rol = relationship("RolUsuario", back_populates="funcionarios")
    cajas = relationship("Caja", back_populates="funcionario")


# -----------------------------
# DEPENDENCIAS DE CAJA
# -----------------------------
class TipoMovimiento(Base):
    __tablename__ = "tipo_movimiento"
    id_tipo_movimiento = Column("ID_TIPO_MOVIMIENTO", Integer, primary_key=True)
    nombre_tipo_movimiento = Column("NOMBRE_TIPO_MOVIMIENTO", String(45), nullable=False)
    conceptos = relationship("ConceptoMovimiento", back_populates="tipo")

class ConceptoMovimiento(Base):
    __tablename__ = "concepto_movimiento"
    id_concepto_movimiento = Column("ID_CONCEPTO_MOVIMIENTO", Integer, primary_key=True)
    nombre_concepto = Column("NOMBRE_CONCEPTO", String(45), nullable=False)
    id_tipo_movimiento = Column(Integer, ForeignKey("tipo_movimiento.ID_TIPO_MOVIMIENTO"), nullable=False)
    tipo = relationship("TipoMovimiento", back_populates="conceptos")
    movimientos = relationship("MovimientoCaja", back_populates="concepto")

# -----------------------------
# TABLAS PRINCIPALES DE CAJA
# -----------------------------
class Caja(Base):
    __tablename__ = "caja"
    id_caja = Column("ID_CAJA", Integer, primary_key=True, autoincrement=True)
    fecha_apertura = Column("FECHA_APERTURA", TIMESTAMP, server_default=func.current_timestamp())
    fecha_cierre = Column("FECHA_CIERRE", TIMESTAMP, nullable=True)
    ID_FUNCIONARIO = Column("ID_FUNCIONARIO", Integer, ForeignKey("funcionarios.ID_FUNCIONARIO"), nullable=False)
    
    saldo_inicio = Column("SALDO_INICIO", Numeric(12, 2), nullable=False)
    saldo_final = Column("SALDO_FINAL", Numeric(12, 2))
    estado_caja = Column("ESTADO_CAJA", SmallInteger, nullable=False, default=1)
    declarado_efectivo = Column("DECLARADO_EFECTIVO", Numeric(12, 2))
    declarado_tarjeta = Column("DECLARADO_TARJETA", Numeric(12, 2))
    declarado_transferencia = Column("DECLARADO_TRANSFERENCIA", Numeric(12, 2))
    diferencia = Column("DIFERENCIA", Numeric(12, 2))

    # CORREGIDO: Apuntar a la clase 'Funcionario' y la relación 'cajas'
    funcionario = relationship("Funcionario", back_populates="cajas")
    movimientos = relationship("MovimientoCaja", back_populates="caja", cascade="all, delete-orphan")

class MovimientoCaja(Base):
    __tablename__ = "movimiento_caja"
    id_movimiento = Column("ID_MOVIMIENTO", Integer, primary_key=True, autoincrement=True)
    id_caja = Column("ID_CAJA", Integer, ForeignKey("caja.ID_CAJA"), nullable=False)
    id_concepto_movimiento = Column(Integer, ForeignKey("concepto_movimiento.ID_CONCEPTO_MOVIMIENTO"), nullable=False)
    id_alquiler = Column("ID_ALQUILER", Integer, nullable=True)
    monto_original = Column("monto_original", Numeric(12, 2), nullable=False)
    divisa_original = Column("divisa_original", String(3), nullable=False, default="GS")
    tipo_cambio = Column("tipo_cambio", Numeric(12, 2), nullable=False)
    monto_base = Column("monto_base", Numeric(12, 2), nullable=False)
    medio_pago = Column("medio_pago", String(20), default="EFECTIVO")
    tarjeta_tipo = Column("tarjeta_tipo", String(20), nullable=True)
    entidad_destino = Column("entidad_destino", String(20), nullable=True)
    destino = Column("destino", String(100), nullable=True)
    referencia_tipo = Column("referencia_tipo", String(20))
    anulado = Column("anulado", SmallInteger, default=0)
    motivo_anulacion = Column("motivo_anulacion", String(255))
    creado_en = Column("creado_en", TIMESTAMP, server_default=func.current_timestamp())
    cierre_parcial = Column("cierre_parcial", SmallInteger, nullable=False, server_default='0')

    caja = relationship("Caja", back_populates="movimientos")
    concepto = relationship("ConceptoMovimiento", back_populates="movimientos")

# --- MÓDULO DE ALQUILER ---
class Alquiler(Base):
    __tablename__ = "alquileres"
    
    id_alquiler = Column("ID_ALQUILER", Integer, primary_key=True, index=True)
    id_cliente = Column("ID_CLIENTE", Integer, ForeignKey("clientes.ID_CLIENTE"), nullable=False)
    id_funcionario = Column("ID_FUNCIONARIO", Integer, ForeignKey("funcionarios.ID_FUNCIONARIO"), nullable=False)
    fecha_inicio = Column("FECHA_INICIO", Date, nullable=False, default=func.current_date())
    estado_alquiler = Column("ESTADO_ALQUILER", String(45), default="Activo") # Ej: Activo, Devuelto, Vencido
    monto_total_pagado = Column("MONTO_PAGADO", DECIMAL(12, 2), nullable=True)
    
    # Relación al movimiento de caja que generó el cobro
    id_movimiento_caja = Column("ID_MOVIMIENTO", Integer, ForeignKey("movimiento_caja.ID_MOVIMIENTO"), nullable=True)
    
    # Relaciones de SQLAlchemy
    cliente = relationship("Cliente")
    funcionario = relationship("Funcionario")
    movimiento_caja = relationship("MovimientoCaja")

    # Relación M:M con Unidad
    unidades = relationship(
        "Unidad",
        secondary=alquiler_unidad_association,
        back_populates="alquileres"
    )
