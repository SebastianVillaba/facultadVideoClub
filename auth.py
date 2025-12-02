# auth.py (Renombrado de utils.py)
from fastapi import Request, HTTPException, status
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from models import Usuario # Importamos el modelo Usuario

# Usamos argon2, como en tu código anterior (aunque el ejemplo usaba bcrypt, mantendremos argon2)
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

def verify_password(plain_password, hashed_password):
    """Verifica si la contraseña plana coincide con el hash."""
    return pwd_context.verify(plain_password, hashed_password)

def hash_password(password):
    """Genera hash seguro de la contraseña."""
    return pwd_context.hash(password)

def authenticate_user(db: Session, nombre_usuario: str, password: str):
    """Busca el usuario y verifica la contraseña."""
    # Nota: El campo en el modelo es NOMBRE_USUARIO
    usuario_db = db.query(Usuario).filter(Usuario.NOMBRE_USUARIO == nombre_usuario).first()
    
    if not usuario_db:
        return False
        
    # Usamos verify_password de este mismo módulo
    if not verify_password(password, usuario_db.CONTRASENA_USUARIO):
        return False
        
    return usuario_db


# --- DEPENDENCIA DE AUTENTICACIÓN ---
def RequiresLogin(request: Request):
    """Dependencia para proteger rutas. Redirige si no hay sesión."""
    if "user_id" not in request.session:
        # Lanza una excepción con código 303 para indicar una redirección
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER, 
            detail="No autorizado",
            headers={"Location": "/login"}
        )
    return request.session["user_id"] # Retorna el ID del usuario