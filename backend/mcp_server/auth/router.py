from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
import json

router = APIRouter(tags=["mcp"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# In a real implementation, this would validate the token against
# the authentication service and return user permissions
def get_current_user(token: str = Depends(oauth2_scheme)):
    """
    Validate MCP token and return user permissions.
    In production, this would verify the JWT token with the Claude deployment.
    """
    # Simulated user - in production, decode and validate JWT
    user_roles = {
        "employee-token": {"role": "employee", "permissions": ["ticket:create", "ticket:read:own"]},
        "manager-token": {"role": "manager", "permissions": ["ticket:create", "ticket:read:team", "ticket:assign", "ticket:escalate"]},
        "hr-token": {"role": "hr", "permissions": ["ticket:create", "ticket:read:all", "ticket:assign", "ticket:close", "ticket:reopen"]},
        "payroll-token": {"role": "payroll", "permissions": ["ticket:read:payroll", "ticket:assign:payroll", "approval:submit"]},
        "admin-token": {"role": "admin", "permissions": ["ticket:create", "ticket:read:all", "ticket:assign", "ticket:close", "ticket:reopen",
                          "approval:submit", "approval:approve", "approval:reject", "user:manage"]},
    }
    
    # Extract username from token (simulated)
    # In production: user_data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    username = token.replace("-token", "") if "-token" in token else "employee"
    
    if username not in user_roles:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    
    return user_roles[username]

@router.post("/verify-permissions")
async def verify_permissions(
    required_permissions: list,
    current_user: dict = Depends(get_current_user),
):
    """Verify that the current user has all required permissions."""
    user_permissions = current_user.get("permissions", [])
    missing = [p for p in required_permissions if p not in user_permissions]
    
    if missing:
        raise HTTPException(
            status_code=403, 
            detail=f"Missing permissions: {', '.join(missing)}"
        )
    
    return {
        "user_role": current_user["role"],
        "has_all_permissions": True,
        "permissions": user_permissions,
    }