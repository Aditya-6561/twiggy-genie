import secrets
import uuid

import jwt

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User

from app.schemas import (
    UserSignup,
    UserLogin,
    UserResponse,
    TokenResponse,
    EvalProfile
)

from app.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)


router = APIRouter(prefix="/api", tags=["Authentication"])

bearer_scheme = HTTPBearer(auto_error=False)

DUMMY_PASSWORD_HASH = hash_password(
    secrets.token_urlsafe(32)
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db)
):

    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise unauthorized

    try:
        user_id = decode_access_token(
            credentials.credentials
        )
    except jwt.InvalidTokenError:
        raise unauthorized

    user = db.get(User, user_id)

    if user is None:
        raise unauthorized

    return user


@router.post(
    "/auth/signup",
    response_model=UserResponse,
    status_code=201
)
def signup(
    data: UserSignup,
    db: Session = Depends(get_db)
):

    email = data.email.lower()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    user = User(
        name=data.name,
        email=email,
        password_hash=hash_password(data.password),
        city=data.city,
        address=data.address,
        lat=data.lat,
        lng=data.lng,
        diet=data.diet,
        allergens=data.allergens,
        budget=data.budget
    )

    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Unable to register user"
        )

    db.refresh(user)

    return user


@router.post(
    "/auth/login",
    response_model=TokenResponse
)
def login(
    data: UserLogin,
    db: Session = Depends(get_db)
):

    user = db.scalar(
        select(User).where(
            User.email == data.email.lower()
        )
    )

    stored_hash = (
        user.password_hash
        if user else DUMMY_PASSWORD_HASH
    )

    valid_password = verify_password(
        data.password,
        stored_hash
    )

    if not user or not valid_password:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    return {
        "token": create_access_token(user.id)
    }


@router.get(
    "/auth/me",
    response_model=UserResponse
)
def get_profile(
    user: User = Depends(get_current_user)
):

    return user


@router.post(
    "/eval/token",
    response_model=TokenResponse
)
def create_eval_token(
    profile: EvalProfile,
    db: Session = Depends(get_db)
):

    user = User(
        name="Evaluation User",
        email=f"eval-{uuid.uuid4().hex}@example.invalid",
        password_hash=hash_password(
            secrets.token_urlsafe(32)
        ),
        city=profile.city,
        diet=profile.diet,
        allergens=profile.allergens,
        budget=profile.budget
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "token": create_access_token(user.id)
    }