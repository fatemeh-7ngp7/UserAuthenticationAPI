from fastapi import FastAPI, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr, Field, ValidationError, field_validator, ConfigDict
from typing import Optional, List, Dict, Any, Union
from datetime import datetime, timezone
from sqlalchemy import create_engine, Column, String, Boolean
from sqlalchemy.orm import sessionmaker, declarative_base, Session, Mapped, mapped_column
from typing_extensions import Annotated

DATABASE_URL = "mysql+pymysql://hamed:123@localhost/user_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class UserDB(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(30), primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), index=True)
    user_name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[str] = mapped_column(String(100), default=lambda: datetime.now(timezone.utc))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
class User(BaseModel):
    name: str
    user_name: str
    email: EmailStr
    password: str
    created_at: Optional[str] = None
    is_active: Optional[bool] = True

    @field_validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v
    
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="FastAPI",
    description="Practice creating a user, authenticating it, and editing and deleting it in the API.",
    version="0.1.0",)

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    name: str
    user_name: str
    email: EmailStr
    created_at: str
    is_active: bool = True  
    password: str

@app.get("/")
async def read_root():
    return {"message": "Welcome to the User API"}

@app.post("/user/", response_model=UserResponse)
async def create_user(user: User, db: Session = Depends(get_db)):
    db_user = db.query(UserDB).filter((UserDB.user_name == user.user_name) | (UserDB.email == user.email)).first()
    if db_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username or email already registered")
    
    new_user = UserDB(
        id=str(datetime.now().timestamp()),
        name=user.name,
        user_name=user.user_name,
        email=user.email,
        password=user.password,
        created_at=str(datetime.now(timezone.utc)),
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return UserResponse.model_validate(new_user)
@app.get("/users/", response_model=List[UserResponse])
async def read_users(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    users = db.query(UserDB).offset(skip).limit(limit).all()
    return [UserResponse.model_validate(user) for user in users]
@app.get("/user/{user_id}", response_model=UserResponse)
async def read_user(user_id: str, db: Session = Depends(get_db)):
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserResponse.model_validate(user)
@app.delete("/user/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: str, db: Session = Depends(get_db)):
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    db.delete(user)
    db.commit()
    return
@app.put("/user/{user_id}", response_model=UserResponse)
async def update_user(user_id: str, user: User, db: Session = Depends(get_db)):
    db_user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    db_user.name = user.name
    db_user.user_name = user.user_name
    db_user.email = user.email
    db_user.password = user.password
    db.commit()
    db.refresh(db_user)
    
    return UserResponse.model_validate(db_user)