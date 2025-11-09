from sqlalchemy import create_engine, String, DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func
from datetime import datetime
from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column
import os

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(30))
    lastname: Mapped[str] = mapped_column(String(30))
    username: Mapped[str] = mapped_column(String(30))
    grade: Mapped[str]
    password: Mapped[str] = mapped_column(String(30))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    def __repr__(self) -> str:
        return (
            f"User(id={self.id!r}, name={self.name!r}, lastname={self.lastname!r}, username={self.username!r}, "
            f"password={self.password!r}, is_admin={self.is_admin!r}),"
        )

class Reword(Base):
    __tablename__ = "Rewords"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str]
    name: Mapped[str] = mapped_column(String(30))
    image_path: Mapped[str]= mapped_column(String(500), nullable=True)
    def __repr__(self) -> str:
        return (
            f"Reword(id={self.id!r}, name={self.name!r}, image_path={self.image_path!r}"
        ) 

# class Grade(Base):
#     __tablename__ = "Grades"
#     id: Mapped[int] = mapped_column(primary_key=True)
#     name: Mapped[str] = mapped_column(String(30))
#     def __repr__(self) -> str:
#         return (
#             f"Grade(id={self.id!r}, name={self.name!r}"
#         )

current_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(current_dir, 'users.db')
engine = create_engine(f'sqlite:///{db_path}')
    
