from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

from app.settings import settings
from app.database import client as database

security = HTTPBearer()

async def is_admin(credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)]) -> bool:
    token = credentials.credentials
    
    try:
        payload = jwt.decode(token, settings.jwt_key, algorithms=settings.jwt_algorithm)
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=401
        )
    
    response = (
        database.table("users")
        .select("*")
        .eq("id", payload.get('sub'))
        .execute()
    )
    
    if len(response.data) < 1:
        raise HTTPException(
            status_code=404
        )

    return response.data[0].get('is_admin')