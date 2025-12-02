from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError # <-- Importante para manejar errores de borrado
from typing import List

from database import get_db
import models as db_models
import schemas

router = APIRouter(
    prefix="/catalogos",
    tags=["Catálogos"]
)

# --- Género ---
@router.post("/generos/", response_model=schemas.Genero)
def crear_genero(genero: schemas.GeneroCreate, db: Session = Depends(get_db)):
    db_genero = db_models.Genero(**genero.dict())
    db.add(db_genero)
    db.commit()
    db.refresh(db_genero)
    return db_genero

@router.get("/generos/", response_model=List[schemas.Genero])
def listar_generos(db: Session = Depends(get_db)):
    return db.query(db_models.Genero).all()

@router.put("/generos/{id_genero}", response_model=schemas.Genero)
def actualizar_genero(id_genero: int, genero: schemas.GeneroCreate, db: Session = Depends(get_db)):
    db_genero = db.query(db_models.Genero).filter(db_models.Genero.id_genero == id_genero).first()
    if not db_genero:
        raise HTTPException(status_code=404, detail="Género no encontrado")
    
    update_data = genero.dict()
    for key, value in update_data.items():
        setattr(db_genero, key, value)
        
    db.commit()
    db.refresh(db_genero)
    return db_genero

@router.delete("/generos/{id_genero}", response_model=dict)
def eliminar_genero(id_genero: int, db: Session = Depends(get_db)):
    db_genero = db.query(db_models.Genero).filter(db_models.Genero.id_genero == id_genero).first()
    if not db_genero:
        raise HTTPException(status_code=404, detail="Género no encontrado")
    
    try:
        db.delete(db_genero)
        db.commit()
        return {"mensaje": "Género eliminado exitosamente"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="No se puede eliminar el género, está siendo utilizado por una o más películas.")

# --- Director ---
@router.post("/directores/", response_model=schemas.Director)
def crear_director(director: schemas.DirectorCreate, db: Session = Depends(get_db)):
    db_director = db_models.Director(**director.dict())
    db.add(db_director)
    db.commit()
    db.refresh(db_director)
    return db_director

@router.get("/directores/", response_model=List[schemas.Director])
def listar_directores(db: Session = Depends(get_db)):
    return db.query(db_models.Director).all()

@router.put("/directores/{id_director}", response_model=schemas.Director)
def actualizar_director(id_director: int, director: schemas.DirectorCreate, db: Session = Depends(get_db)):
    db_director = db.query(db_models.Director).filter(db_models.Director.id_director == id_director).first()
    if not db_director:
        raise HTTPException(status_code=404, detail="Director no encontrado")
    
    update_data = director.dict()
    for key, value in update_data.items():
        setattr(db_director, key, value)
        
    db.commit()
    db.refresh(db_director)
    return db_director

@router.delete("/directores/{id_director}", response_model=dict)
def eliminar_director(id_director: int, db: Session = Depends(get_db)):
    db_director = db.query(db_models.Director).filter(db_models.Director.id_director == id_director).first()
    if not db_director:
        raise HTTPException(status_code=404, detail="Director no encontrado")
    
    try:
        db.delete(db_director)
        db.commit()
        return {"mensaje": "Director eliminado exitosamente"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="No se puede eliminar el director, está siendo utilizado por una o más películas.")

# --- Actor ---
@router.post("/actores/", response_model=schemas.Actor)
def crear_actor(actor: schemas.ActorCreate, db: Session = Depends(get_db)):
    db_actor = db_models.Actor(**actor.dict())
    db.add(db_actor)
    db.commit()
    db.refresh(db_actor)
    return db_actor

@router.get("/actores/", response_model=List[schemas.Actor])
def listar_actores(db: Session = Depends(get_db)):
    return db.query(db_models.Actor).all()

@router.put("/actores/{id_actor}", response_model=schemas.Actor)
def actualizar_actor(id_actor: int, actor: schemas.ActorCreate, db: Session = Depends(get_db)):
    db_actor = db.query(db_models.Actor).filter(db_models.Actor.id_actor == id_actor).first()
    if not db_actor:
        raise HTTPException(status_code=404, detail="Actor no encontrado")
    
    update_data = actor.dict()
    for key, value in update_data.items():
        setattr(db_actor, key, value)
        
    db.commit()
    db.refresh(db_actor)
    return db_actor

@router.delete("/actores/{id_actor}", response_model=dict)
def eliminar_actor(id_actor: int, db: Session = Depends(get_db)):
    db_actor = db.query(db_models.Actor).filter(db_models.Actor.id_actor == id_actor).first()
    if not db_actor:
        raise HTTPException(status_code=404, detail="Actor no encontrado")
    
    try:
        db.delete(db_actor)
        db.commit()
        return {"mensaje": "Actor eliminado exitosamente"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="No se puede eliminar el actor, está asociado a una o más películas.")

# --- Idioma ---
@router.post("/idiomas/", response_model=schemas.Idioma)
def crear_idioma(idioma: schemas.IdiomaCreate, db: Session = Depends(get_db)):
    db_idioma = db_models.Idioma(**idioma.dict())
    db.add(db_idioma)
    db.commit()
    db.refresh(db_idioma)
    return db_idioma

@router.get("/idiomas/", response_model=List[schemas.Idioma])
def listar_idiomas(db: Session = Depends(get_db)):
    return db.query(db_models.Idioma).all()

@router.put("/idiomas/{id_idioma}", response_model=schemas.Idioma)
def actualizar_idioma(id_idioma: int, idioma: schemas.IdiomaCreate, db: Session = Depends(get_db)):
    db_idioma = db.query(db_models.Idioma).filter(db_models.Idioma.id_idioma == id_idioma).first()
    if not db_idioma:
        raise HTTPException(status_code=404, detail="Idioma no encontrado")
    
    update_data = idioma.dict()
    for key, value in update_data.items():
        setattr(db_idioma, key, value)
        
    db.commit()
    db.refresh(db_idioma)
    return db_idioma

@router.delete("/idiomas/{id_idioma}", response_model=dict)
def eliminar_idioma(id_idioma: int, db: Session = Depends(get_db)):
    db_idioma = db.query(db_models.Idioma).filter(db_models.Idioma.id_idioma == id_idioma).first()
    if not db_idioma:
        raise HTTPException(status_code=404, detail="Idioma no encontrado")
    
    try:
        db.delete(db_idioma)
        db.commit()
        return {"mensaje": "Idioma eliminado exitosamente"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="No se puede eliminar el idioma, está siendo utilizado por una o más películas.")

# --- Clasificación ---
@router.post("/clasificaciones/", response_model=schemas.Clasificacion)
def crear_clasificacion(clasificacion: schemas.ClasificacionCreate, db: Session = Depends(get_db)):
    db_clasificacion = db_models.Clasificacion(**clasificacion.dict())
    db.add(db_clasificacion)
    db.commit()
    db.refresh(db_clasificacion)
    return db_clasificacion

@router.get("/clasificaciones/", response_model=List[schemas.Clasificacion])
def listar_clasificaciones(db: Session = Depends(get_db)):
    return db.query(db_models.Clasificacion).all()

@router.put("/clasificaciones/{id_clasificacion}", response_model=schemas.Clasificacion)
def actualizar_clasificacion(id_clasificacion: int, clasificacion: schemas.ClasificacionCreate, db: Session = Depends(get_db)):
    db_clasificacion = db.query(db_models.Clasificacion).filter(db_models.Clasificacion.id_clasificacion == id_clasificacion).first()
    if not db_clasificacion:
        raise HTTPException(status_code=404, detail="Clasificación no encontrada")
    
    update_data = clasificacion.dict()
    for key, value in update_data.items():
        setattr(db_clasificacion, key, value)
        
    db.commit()
    db.refresh(db_clasificacion)
    return db_clasificacion

@router.delete("/clasificaciones/{id_clasificacion}", response_model=dict)
def eliminar_clasificacion(id_clasificacion: int, db: Session = Depends(get_db)):
    db_clasificacion = db.query(db_models.Clasificacion).filter(db_models.Clasificacion.id_clasificacion == id_clasificacion).first()
    if not db_clasificacion:
        raise HTTPException(status_code=404, detail="Clasificación no encontrada")
    
    try:
        db.delete(db_clasificacion)
        db.commit()
        return {"mensaje": "Clasificación eliminada exitosamente"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="No se puede eliminar la clasificación, está siendo utilizada por una o más películas.")

# --- Estado de Unidad ---
@router.post("/estados_unidad/", response_model=schemas.EstadoUnidad)
def crear_estado_unidad(estado: schemas.EstadoUnidadCreate, db: Session = Depends(get_db)):
    db_estado = db_models.EstadoUnidad(**estado.dict())
    db.add(db_estado)
    db.commit()
    db.refresh(db_estado)
    return db_estado

@router.get("/estados_unidad/", response_model=List[schemas.EstadoUnidad])
def listar_estados_unidad(db: Session = Depends(get_db)):
    return db.query(db_models.EstadoUnidad).all()

@router.put("/estados_unidad/{id_estado}", response_model=schemas.EstadoUnidad)
def actualizar_estado_unidad(id_estado: int, estado: schemas.EstadoUnidadCreate, db: Session = Depends(get_db)):
    db_estado = db.query(db_models.EstadoUnidad).filter(db_models.EstadoUnidad.id_estado_unidad == id_estado).first()
    if not db_estado:
        raise HTTPException(status_code=404, detail="Estado de unidad no encontrado")
    
    update_data = estado.dict()
    for key, value in update_data.items():
        setattr(db_estado, key, value)
        
    db.commit()
    db.refresh(db_estado)
    return db_estado

@router.delete("/estados_unidad/{id_estado}", response_model=dict)
def eliminar_estado_unidad(id_estado: int, db: Session = Depends(get_db)):
    db_estado = db.query(db_models.EstadoUnidad).filter(db_models.EstadoUnidad.id_estado_unidad == id_estado).first()
    if not db_estado:
        raise HTTPException(status_code=404, detail="Estado de unidad no encontrado")
    
    try:
        db.delete(db_estado)
        db.commit()
        return {"mensaje": "Estado de unidad eliminado exitosamente"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="No se puede eliminar el estado, está siendo utilizado por una o más unidades.")

# --- Tipo de Película (Parámetros de Alquiler) ---
@router.post("/tipos_pelicula/", response_model=schemas.TipoPelicula)
def definir_parametros_alquiler(
    parametro: schemas.TipoPeliculaCreate, 
    db: Session = Depends(get_db)
):
    db_tipo = db_models.TipoPelicula(**parametro.dict())
    db.add(db_tipo)
    db.commit()
    db.refresh(db_tipo)
    return db_tipo

@router.get("/tipos_pelicula/", response_model=List[schemas.TipoPelicula])
def listar_tipos_pelicula(db: Session = Depends(get_db)):
    return db.query(db_models.TipoPelicula).all()

@router.put("/tipos_pelicula/{id_tipo}", response_model=schemas.TipoPelicula)
def actualizar_tipo_pelicula(id_tipo: int, parametro: schemas.TipoPeliculaCreate, db: Session = Depends(get_db)):
    db_tipo = db.query(db_models.TipoPelicula).filter(db_models.TipoPelicula.id_tipo_pelicula == id_tipo).first()
    if not db_tipo:
        raise HTTPException(status_code=404, detail="Tipo de película no encontrado")
    
    # Usamos exclude_unset=True para actualizar solo los campos enviados en el JSON
    update_data = parametro.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_tipo, key, value)
        
    db.commit()
    db.refresh(db_tipo)
    return db_tipo

@router.delete("/tipos_pelicula/{id_tipo}", response_model=dict)
def eliminar_tipo_pelicula(id_tipo: int, db: Session = Depends(get_db)):
    db_tipo = db.query(db_models.TipoPelicula).filter(db_models.TipoPelicula.id_tipo_pelicula == id_tipo).first()
    if not db_tipo:
        raise HTTPException(status_code=404, detail="Tipo de película no encontrado")
    
    try:
        db.delete(db_tipo)
        db.commit()
        return {"mensaje": "Tipo de película eliminado exitosamente"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="No se puede eliminar el tipo, está siendo utilizado por una o más películas.")