from fastapi import FastAPI, Depends, Request, Form, status, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session, sessionmaker
from starlette.middleware.sessions import SessionMiddleware 
from datetime import date

# Solo importamos de 'database' aquí
from database import engine, Base, get_db, templates
# Importamos TODOS los modelos para que Base los conozca
import models 
# Importar modelos específicos para las rutas de funcionarios y usuarios
from models import (
    Funcionario, RolUsuario, Usuario, TipoDocumento, 
    TipoMovimiento, ConceptoMovimiento, Cliente, UsuarioVinculado 
)
from reportes import (
    pdf_peliculas_top, pdf_clientes_top, pdf_recaudacion, pdf_stock,
    pdf_bajas, pdf_ingresos_por
)


# Import de funciones de autenticación
from auth import authenticate_user, hash_password, verify_password, RequiresLogin # De auth.py

from routes import peliculas as routes_peliculas
from routes import catalogos as routes_catalogos
from routes import clientes as routes_clientes
from routes import caja_rutas
from routes import alquileres as routes_alquileres
from routes import reportes as routes_reportes

app = FastAPI(title="Proyecto Video Club")

Base.metadata.create_all(bind=engine)

#  MIDDLEWARE DE SESIÓN 
# Secreto necesario para firmar la cookie de sesión.
app.add_middleware(SessionMiddleware, secret_key="clave-ultra-secreta-cambiar",  max_age=300 )

app.mount("/static", StaticFiles(directory="static"), name="static")

# Incluir las rutas)
app.include_router(routes_peliculas.router)
app.include_router(routes_catalogos.router)
app.include_router(routes_clientes.router)
app.include_router(caja_rutas.router)
app.include_router(routes_alquileres.router)
app.include_router(routes_reportes.router)

# --- RUTA PRINCIPAL (Protegida) ---
@app.get("/")
def read_index(request: Request, db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)):
    
    peliculas = routes_peliculas.get_peliculas_activas(db=db) 
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "peliculas": peliculas
    })

# --- LOGIN / LOGOUT ---
@app.get("/login")
def login_page(request: Request):
    
    if "user_id" in request.session:
        return RedirectResponse("/", status_code=status.HTTP_302_FOUND)
    # Se añade 'error' para mostrar mensajes en la plantilla
    return templates.TemplateResponse("login.html", {"request": request, "error": None})

@app.post("/login")
def login(request: Request, NOMBRE_USUARIO: str = Form(...), CONTRASENA_USUARIO: str = Form(...), db: Session = Depends(get_db)):

    print("---- LOGIN DEBUG ----")
    print("Usuario ingresado:", NOMBRE_USUARIO)
    print("Contraseña ingresada:", CONTRASENA_USUARIO)

    # Buscar usuario manualmente antes de autenticar
    usuario_db = db.query(Usuario).filter(Usuario.NOMBRE_USUARIO == NOMBRE_USUARIO).first()

    if not usuario_db:
        print(" No se encontró el usuario en la base de datos")
    else:
        print("Usuario encontrado:", usuario_db.NOMBRE_USUARIO)
        print("Hash guardado en BD:", usuario_db.CONTRASENA_USUARIO)

    # Aquí intenta autenticar
    usuario_verificado = authenticate_user(db, NOMBRE_USUARIO, CONTRASENA_USUARIO)
    
    if not usuario_verificado:
        print(" Error: contraseña incorrecta o usuario no válido")
        return templates.TemplateResponse("login.html", {"request": request, "error": "Usuario o Contraseña Incorrecta"})
    
    print(" Login exitoso para:", usuario_verificado.NOMBRE_USUARIO)

    # Guardamos la información en la sesión
    request.session["user_id"] = usuario_verificado.ID_USUARIO
    request.session["user_name"] = usuario_verificado.NOMBRE_USUARIO
    
    return RedirectResponse("/", status_code=status.HTTP_302_FOUND)


@app.get("/logout")
def logout(request: Request):
    request.session.clear() # Borra toda la información de la sesión
    return RedirectResponse("/login", status_code=status.HTTP_302_FOUND)

# --- FUNCIONARIOS (Rutas protegidas) ---

@app.get("/funcionarios")
def list_funcionarios(request: Request, db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)):
    funcionarios = db.query(Funcionario).all()
    return templates.TemplateResponse("funcionarios.html", {"request": request, "funcionarios": funcionarios})

@app.get("/funcionarios/form")
def funcionario_form(request: Request, db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)):
    tipos_documento = db.query(TipoDocumento).all()
    usuarios_disponibles = db.query(Usuario).filter(Usuario.ID_FUNCIONARIO == None).all()
    roles = db.query(RolUsuario).all()
    return templates.TemplateResponse(
        "funcionarios_form.html", 
        {
            "request": request, 
            "tipos_documento": tipos_documento,
            "usuarios_disponibles": usuarios_disponibles,
            "roles": roles 
        }
    )

@app.post("/funcionarios")
def create_funcionario(
    NOMBRE: str = Form(...), APELLIDO: str = Form(...), NUMERO_DOCUMENTO: str = Form(...), 
    ID_TIPO_DOCUMENTO: int = Form(...), 
    ID_ROL: int = Form(...),
    ID_USUARIO: int = Form(0),
    db: Session = Depends(get_db), 
    user_id: int = Depends(RequiresLogin)
):
    f = Funcionario(
        NOMBRE=NOMBRE, 
        APELLIDO=APELLIDO, 
        NUMERO_DOCUMENTO=NUMERO_DOCUMENTO, 
        ID_TIPO_DOCUMENTO=ID_TIPO_DOCUMENTO,
        ID_ROL=ID_ROL  
    )
    db.add(f)

    # Si se seleccionó un usuario, lo vinculamos al funcionario recién creado
    if ID_USUARIO != 0:
        usuario_a_vincular = db.get(Usuario, ID_USUARIO)
        if usuario_a_vincular:
            usuario_a_vincular.ID_FUNCIONARIO = f.ID_FUNCIONARIO
            db.commit()
    return RedirectResponse(url="/funcionarios", status_code=status.HTTP_303_SEE_OTHER)

@app.get("/funcionarios/{id}/edit")
def edit_funcionario_form(id: int, request: Request, db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)):
    funcionario = db.get(Funcionario, id) 
    tipos_documento = db.query(TipoDocumento).all()
    
    # Busca usuarios libres O el usuario que ya está asignado a ESTE funcionario
    usuarios_disponibles = db.query(Usuario).filter(
        (Usuario.ID_FUNCIONARIO == None) | (Usuario.ID_FUNCIONARIO == id)
    ).all()
    
    return templates.TemplateResponse(
        "funcionarios_form.html", 
        {
            "request": request, 
            "tipos_documento": tipos_documento, 
            "funcionario": funcionario,
            "usuarios_disponibles": usuarios_disponibles
        }
    )

@app.post("/funcionarios/{id}/edit")
def update_funcionario(
    id: int, NOMBRE: str = Form(...), APELLIDO: str = Form(...), NUMERO_DOCUMENTO: str = Form(...), 
    ID_TIPO_DOCUMENTO: int = Form(...), 
    ID_USUARIO: int = Form(0), # <-- AÑADIR ESTA LÍNEA
    db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)
):
    f = db.get(Funcionario, id) # Corrección: usa db.get()
    if f:
        f.NOMBRE = NOMBRE
        f.APELLIDO = APELLIDO
        f.NUMERO_DOCUMENTO = NUMERO_DOCUMENTO
        f.ID_TIPO_DOCUMENTO = ID_TIPO_DOCUMENTO

        usuario_actual = db.query(Usuario).filter(Usuario.ID_FUNCIONARIO == id).first()
        
        if ID_USUARIO == 0:
            if usuario_actual:
                usuario_actual.ID_FUNCIONARIO = None
        else:
            if usuario_actual and usuario_actual.ID_USUARIO != ID_USUARIO:
                usuario_actual.ID_FUNCIONARIO = None
            
            usuario_a_vincular = db.get(Usuario, ID_USUARIO)
            if usuario_a_vincular:
                usuario_a_vincular.ID_FUNCIONARIO = id
        
        db.commit()        
    return RedirectResponse(url="/funcionarios", status_code=status.HTTP_303_SEE_OTHER)

@app.post("/funcionarios/{id}/delete")
def delete_funcionario(id: int, db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)):
    f = db.query(Funcionario).get(id)
    if f:
        db.delete(f)
        db.commit()
    return RedirectResponse(url="/funcionarios", status_code=status.HTTP_303_SEE_OTHER)

# --- USUARIOS (Rutas protegidas) ---

@app.get("/usuarios")
def list_usuarios(request: Request, db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)):
    usuarios = db.query(Usuario).all()
    return templates.TemplateResponse("usuarios.html", {"request": request, "usuarios": usuarios})

@app.get("/usuarios/form")
def usuario_form(request: Request, db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)):
    roles = db.query(RolUsuario).all()
    funcionarios_disponibles = db.query(Funcionario).filter(Funcionario.usuario == None).all()
    return templates.TemplateResponse(
        "usuarios_form.html", 
        {"request": request, "roles": roles, "funcionarios_disponibles": funcionarios_disponibles}
    )

@app.post("/usuarios")
def create_usuario(
    NOMBRE_USUARIO: str = Form(...), CONTRASENA_USUARIO: str = Form(...), ID_ROL: int = Form(...),
    ID_FUNCIONARIO: int = Form(None), db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)
):
    hashed_pass = hash_password(CONTRASENA_USUARIO)
    u = Usuario(
        NOMBRE_USUARIO=NOMBRE_USUARIO, CONTRASENA_USUARIO=hashed_pass, ID_ROL=ID_ROL,
        ID_FUNCIONARIO=ID_FUNCIONARIO if ID_FUNCIONARIO and ID_FUNCIONARIO != 0 else None
    )
    db.add(u)
    db.commit()
    return RedirectResponse(url="/usuarios", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/usuarios/{id}/edit")
def edit_usuario_form(id: int, request: Request, db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)):
    usuario = db.query(Usuario).get(id)
    roles = db.query(RolUsuario).all()
    funcionarios_disponibles = db.query(Funcionario).filter(
        (Funcionario.usuario == None) | (Funcionario.ID_FUNCIONARIO == usuario.ID_FUNCIONARIO)
    ).all()
    return templates.TemplateResponse(
        "usuarios_form.html", 
        {"request": request, "roles": roles, "usuario": usuario, "funcionarios_disponibles": funcionarios_disponibles}
    )

@app.post("/usuarios/{id}/edit")
def update_usuario(
    id: int, NOMBRE_USUARIO: str = Form(...), CONTRASENA_USUARIO: str = Form(''), ID_ROL: int = Form(...),
    ID_FUNCIONARIO: int = Form(None), db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)
):
    u = db.query(Usuario).get(id)
    if u:
        u.NOMBRE_USUARIO = NOMBRE_USUARIO
        u.ID_ROL = ID_ROL
        u.ID_FUNCIONARIO = ID_FUNCIONARIO if ID_FUNCIONARIO and ID_FUNCIONARIO != 0 else None 
        
        if CONTRASENA_USUARIO:
            u.CONTRASENA_USUARIO = hash_password(CONTRASENA_USUARIO)
            
        db.commit()
    return RedirectResponse(url="/usuarios", status_code=status.HTTP_303_SEE_OTHER)

@app.post("/usuarios/{id}/delete")
def delete_usuario(id: int, db: Session = Depends(get_db), user_id: int = Depends(RequiresLogin)):
    u = db.query(Usuario).get(id)
    if u:
        db.delete(u)
        db.commit()
    return RedirectResponse(url="/usuarios", status_code=status.HTTP_303_SEE_OTHER)


# Ruta principal para la interfaz de películas 
@app.get("/interfaz_peliculas")
def get_home(request: Request, db: Session = Depends(get_db)):
    """
    Ruta principal que renderiza la página de inicio
    y muestra las películas activas.
    """
    # --- ESTA ES LA LÍNEA MODIFICADA ---
    # Usamos la nueva función interna sin filtros
    peliculas = routes_peliculas.get_peliculas_activas(db=db) 
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "peliculas": peliculas
    })

@app.get("/parametros")
def get_parametros_page(request: Request, db: Session = Depends(get_db)):
    """
    Ruta para la página de administración de Parámetros de Alquiler.
    """
    # Pasamos los tipos de película al template para construir la tabla inicial
    tipos_pelicula = db.query(models.TipoPelicula).all()
    
    return templates.TemplateResponse("parametros.html", {
        "request": request,
        "tipos_pelicula": tipos_pelicula
    })

@app.get("/catalogos-admin")
def get_catalogos_admin_page(request: Request, db: Session = Depends(get_db)):
    """
    Ruta para la página de administración de todos los catálogos
    (Géneros, Actores, Directores, etc.).
    """
    try:
        # Cargamos todos los catálogos
        context = {
            "request": request,
            "generos": db.query(models.Genero).all(),
            "directores": db.query(models.Director).all(),
            "actores": db.query(models.Actor).all(),
            "idiomas": db.query(models.Idioma).all(),
            "clasificaciones": db.query(models.Clasificacion).all(),
            "estados": db.query(models.EstadoUnidad).all()
        }
        return templates.TemplateResponse("catalogos.html", context)
    except Exception as e:
        print(f"Error al cargar catálogos: {e}")
        # Idealmente, aquí renderizarías una página de error
        return templates.TemplateResponse("catalogos.html", {"request": request})

# ------------------------------------------------------------
# SEMILLAS MÍNIMAS
# ------------------------------------------------------------
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

@app.on_event("startup")
def seed_minima():
    with SessionLocal() as db:
        try:
            # --- Rol por defecto ---
            rol_admin = db.query(RolUsuario).filter_by(NOMBRE_ROL="Administrador").first() 
            if not rol_admin:
                rol_admin = RolUsuario(NOMBRE_ROL="Administrador") 
                db.add(rol_admin)
                db.commit()
                db.refresh(rol_admin)

            # --- Funcionario por defecto (CORREGIDO) ---
            if not db.query(Funcionario).first():
                # Asegurarse de que exista al menos un tipo de documento
                tipo_doc = db.query(TipoDocumento).first()
                if not tipo_doc:
                    tipo_doc = TipoDocumento(ID_TIPO_DOCUMENTO=1, NOMBRE_DOCUMENTO="Cédula")
                    db.add(tipo_doc)
                    db.commit()
                    db.refresh(tipo_doc)
                
                # Crear funcionario de prueba completo
                db.add(Funcionario(
                    NOMBRE="Raquel",
                    APELLIDO="Caja",
                    NUMERO_DOCUMENTO="123456",
                    ID_TIPO_DOCUMENTO=tipo_doc.ID_TIPO_DOCUMENTO, # Campo requerido
                    ID_ROL=rol_admin.ID_ROL 
                ))
                db.commit()
            
            # --- Semillas de Caja (TU CÓDIGO) ---
            tipo_ingreso = db.query(TipoMovimiento).filter_by(nombre_tipo_movimiento="INGRESO").first()
            if not tipo_ingreso:
                tipo_ingreso = TipoMovimiento(nombre_tipo_movimiento="INGRESO")
                db.add(tipo_ingreso)

            tipo_egreso = db.query(TipoMovimiento).filter_by(nombre_tipo_movimiento="EGRESO").first()
            if not tipo_egreso:
                tipo_egreso = TipoMovimiento(nombre_tipo_movimiento="EGRESO")
                db.add(tipo_egreso)
            
            db.commit() 

            conceptos_requeridos = {
                "Alquiler": tipo_ingreso,
                "Multa": tipo_ingreso,
                "Venta": tipo_ingreso,
                "Gasto": tipo_egreso,
                "Ajuste IN": tipo_ingreso,
                "Ajuste OUT": tipo_egreso
            }

            for nombre, tipo_obj in conceptos_requeridos.items():
                if not db.query(ConceptoMovimiento).filter_by(nombre_concepto=nombre).first():
                    db.add(ConceptoMovimiento(
                        nombre_concepto=nombre,
                        id_tipo_movimiento=tipo_obj.id_tipo_movimiento
                    ))
            
            db.commit() 
            
            print("✅ Semillas mínimas insertadas correctamente.")
        except Exception as e:
            print(f"⚠️ Error al insertar semillas mínimas: {e}")
            db.rollback() # Asegúrate de hacer rollback si algo falla
