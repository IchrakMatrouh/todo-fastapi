# models.py
from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, nullable=False, max_length=255)
    full_name: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    tasks: List["Task"] = Relationship(back_populates="owner")


class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(nullable=False, max_length=255)
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    due_at: Optional[datetime] = None
    reminder_at: Optional[datetime] = None  # when to send reminder
    completed: bool = Field(default=False)
    completed_at: Optional[datetime] = None
    owner_id: Optional[int] = Field(default=None, foreign_key="user.id")
    reminder_sent: bool = Field(default=False)

    owner: Optional[User] = Relationship(back_populates="tasks")
