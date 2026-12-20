from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import User
from app.schemas.users import StatsOut, UserCreate, UserOut
from app.services import game_service as gs

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserOut, status_code=201)
def create(body: UserCreate, db: Session = Depends(get_db)):
    return gs.create_user(db, body.username)


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    return list(db.scalars(select(User).order_by(User.id)))


@router.get("/{user_id}/statistics", response_model=StatsOut)
def statistics(user_id: int, db: Session = Depends(get_db)):
    return gs.user_statistics(db, user_id)
