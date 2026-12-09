from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import User, database
from backend.security import token_hash

Database = Annotated[Session, Depends(database)]
Bearer = Annotated[
    HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
]


def current_user(db: Database, credentials: Bearer) -> User:
    if credentials:
        user = db.scalar(
            select(User).where(User.token_hash == token_hash(credentials.credentials))
        )
        if user:
            return user
    raise HTTPException(401, "Invalid token", headers={"WWW-Authenticate": "Bearer"})


Account = Annotated[User, Depends(current_user)]
