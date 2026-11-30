from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = 'postgresql+psycopg://postgres:admin@localhost:5432/web_dz7'

engine = create_engine(DATABASE_URL, echo=False)

SessionLocal = sessionmaker(
    expire_on_commit=False, 
    autoflush=False, 
    bind=engine
)

class Base(DeclarativeBase):
    pass
