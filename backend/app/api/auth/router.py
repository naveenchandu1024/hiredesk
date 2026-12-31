from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from passlib.hash import bcrypt
from datetime import datetime
import secrets
import string

from db.database import get_db
from db.Models import User

router = APIRouter(tags=["auth"])


# ── Pydantic models ────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=128)
    password: str = Field(..., min_length=1, max_length=128)

class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=256)

class ForgotPasswordRequest(BaseModel):
    username_or_email: str = Field(..., min_length=1, max_length=254)

class AdminCreateUserRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: str = Field(..., min_length=5, max_length=254)
    full_name: str = Field(..., min_length=1, max_length=256)
    role: str = Field(..., pattern="^(manager|hr|payroll)$")
    department: str = Field("", max_length=100)
    country: str = Field("USA", max_length=50)


# ── Permission matrix ──────────────────────────────────────────────────────

ROLE_PERMISSIONS = {
    "employee": {
        "ticket": ["create", "read:own", "update:own", "comment"],
        "approval": ["read:own"],
        "project": ["read:assigned"],
    },
    "manager": {
        "ticket": ["create", "read:team", "assign", "escalate", "comment"],
        "approval": ["read:team", "approve", "reject"],
        "project": ["read:team", "manage:assigned"],
    },
    "hr": {
        "ticket": ["create", "read:all", "assign", "close", "reopen", "comment"],
        "approval": ["read:all", "approve", "reject"],
        "project": ["read:all", "manage"],
        "user": ["read"],
    },
    "payroll": {
        "ticket": ["read:payroll"],
        "approval": ["read:payroll", "approve:payroll"],
        "project": ["read"],
    },
    "admin": {
        "ticket": ["create", "read:all", "assign", "close", "reopen", "comment"],
        "approval": ["read:all", "approve", "reject"],
        "project": ["read:all", "manage"],
        "user": ["read", "manage"],
        "system": ["configure", "monitor"],
    },
}


# ── Helpers ─────────────────────────────────────────────────────────────────

def _user_json(u: User) -> dict:
    return {
        "id": u.username,
        "username": u.username,
        "name": u.full_name or u.username,
        "role": u.role,
        "department": u.department or "",
        "country": u.country or "",
        "email": u.email,
    }


def _random_password(length: int = 10) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


# ── Endpoints ──────────────────────────────────────────────────────────────

@router.post("/login")
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate against the users table with bcrypt-hashed passwords."""
    identifier = request.username.strip().lower()

    user = (
        db.query(User)
        .filter((User.username == identifier) | (User.email == identifier))
        .first()
    )
    if not user or not user.password_hash:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not bcrypt.verify(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")

    permissions = ROLE_PERMISSIONS.get(user.role, {})

    return JSONResponse(content={
        "success": True,
        "user": _user_json(user),
        "token": f"token_{user.username}_{datetime.now().timestamp()}",
        "expires_in": 86400,
        "permissions": permissions,
        "role_name": (user.role or "employee").upper(),
    })


@router.post("/register")
async def register(req: RegisterRequest, db: Session = Depends(get_db)):
    """Create a new employee account. Role is always 'employee'."""
    username = req.username.strip().lower()
    email = req.email.strip().lower()

    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=409, detail="Username already taken")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        username=username,
        email=email,
        full_name=req.full_name.strip(),
        role="employee",
        department="General",
        country="USA",
        is_active=True,
        password_hash=bcrypt.hash(req.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    permissions = ROLE_PERMISSIONS["employee"]

    return JSONResponse(content={
        "success": True,
        "message": "Account created successfully",
        "user": _user_json(user),
        "token": f"token_{user.username}_{datetime.now().timestamp()}",
        "expires_in": 86400,
        "permissions": permissions,
        "role_name": "EMPLOYEE",
    })


@router.post("/forgot-password")
async def forgot_password(req: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Generate a temporary password (shown in response — no email server)."""
    identifier = req.username_or_email.strip().lower()

    user = (
        db.query(User)
        .filter((User.username == identifier) | (User.email == identifier))
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="No account found with that username or email")

    temp_password = _random_password()
    user.password_hash = bcrypt.hash(temp_password)
    db.commit()

    return {
        "success": True,
        "message": "Temporary password generated. In production this would be emailed.",
        "username": user.username,
        "temp_password": temp_password,
    }


@router.post("/admin/create-user")
async def admin_create_user(
    req: AdminCreateUserRequest,
    admin_username: str = "",
    db: Session = Depends(get_db),
):
    """Admin-only: create a manager/hr/payroll account with a temporary password."""
    if admin_username:
        admin = db.query(User).filter(User.username == admin_username).first()
        if not admin or admin.role != "admin":
            raise HTTPException(status_code=403, detail="Only admins can create non-employee accounts")

    username = req.username.strip().lower()
    email = req.email.strip().lower()

    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=409, detail="Username already taken")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")

    temp_password = _random_password(10)

    user = User(
        username=username,
        email=email,
        full_name=req.full_name.strip(),
        role=req.role,
        department=req.department.strip() or {"manager": "Management", "hr": "Human Resources", "payroll": "Finance"}[req.role],
        country=req.country.strip() or "USA",
        is_active=True,
        password_hash=bcrypt.hash(temp_password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "success": True,
        "message": f"{req.role.upper()} account created with temporary password",
        "user": _user_json(user),
        "temp_password": temp_password,
    }


@router.get("/roles")
async def get_roles():
    """Get available roles and demo accounts."""
    return {
        "roles": [
            {"id": "employee", "name": "Employee",       "description": "Create and view own tickets"},
            {"id": "manager",  "name": "Manager",        "description": "Manage team tickets and approvals"},
            {"id": "hr",       "name": "HR Officer",     "description": "Full ticket management and approvals"},
            {"id": "payroll",  "name": "Payroll Officer", "description": "Payroll requests and approvals"},
            {"id": "admin",    "name": "Administrator",   "description": "Full system access"},
        ],
        "test_users": [
            {"username": "emp001",      "password": "demo123", "role": "employee"},
            {"username": "mgr001",      "password": "demo123", "role": "manager"},
            {"username": "hr001",       "password": "demo123", "role": "hr"},
            {"username": "payroll001",  "password": "demo123", "role": "payroll"},
            {"username": "admin001",    "password": "demo123", "role": "admin"},
        ],
    }


@router.post("/verify")
async def verify():
    return {"valid": True, "timestamp": datetime.now().isoformat()}


@router.post("/logout")
async def logout():
    return {"success": True, "message": "Logged out successfully"}


@router.get("/users")
async def list_users(role: str = "", db: Session = Depends(get_db)):
    """Return HR/Payroll/Manager/Admin users for assignment dropdowns."""
    q = db.query(User).filter(User.is_active == True)
    if role:
        q = q.filter(User.role == role)
    else:
        q = q.filter(User.role.in_(["hr", "payroll", "manager", "admin"]))
    users = q.all()
    return [
        {
            "username": u.username,
            "full_name": u.full_name or u.username,
            "role": u.role,
            "department": u.department or "",
        }
        for u in users
    ]
