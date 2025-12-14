# main.py
from fastapi import FastAPI, Depends, HTTPException
from sqlmodel import Session, select
from typing import List
from database import init_db, get_session, engine
from models import User, Task
from schemas import UserCreate, UserRead, TaskCreate, TaskRead, TaskUpdate
from task_scheduler import scheduler
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()

app = FastAPI(title="Todo Task Manager")

@app.on_event("startup")
def on_startup():
    init_db()
    if not scheduler.running:
        scheduler.start()

@app.on_event("shutdown")
def on_shutdown():
    if scheduler.running:
        scheduler.shutdown()

# User endpoints
@app.post("/users", response_model=UserRead)
def create_user(data: UserCreate, session: Session = Depends(get_session)):
    user = User(email=data.email, full_name=data.full_name)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user

@app.get("/users/{user_id}", response_model=UserRead)
def get_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# Task endpoints
@app.post("/tasks", response_model=TaskRead)
def create_task(payload: TaskCreate, session: Session = Depends(get_session)):
    task = Task(**payload.dict())
    session.add(task)
    session.commit()
    session.refresh(task)
    return task

@app.get("/tasks", response_model=List[TaskRead])
def list_tasks(skip: int = 0, limit: int = 100, session: Session = Depends(get_session)):
    tasks = session.exec(select(Task).offset(skip).limit(limit)).all()
    return tasks

@app.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task_id: int, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@app.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(task_id: int, payload: TaskUpdate, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    updated = payload.dict(exclude_unset=True)
    for k, v in updated.items():
        setattr(task, k, v)
    if "completed" in updated and updated["completed"] is True:
        task.completed_at = datetime.utcnow()
    session.add(task)
    session.commit()
    session.refresh(task)
    return task

@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    session.delete(task)
    session.commit()
    return {"ok": True}

# Endpoint: monthly statistics
@app.get("/stats/monthly")
def monthly_stats(year: int = None, session: Session = Depends(get_session)):
    """
    Returns monthly stats for a year:
    total_created, total_completed, total_overdue, reminders_sent (grouped by month).
    """
    from datetime import datetime
    import calendar
    if year is None:
        year = datetime.utcnow().year

    results = []
    for month in range(1, 13):
        start = datetime(year, month, 1)
        if month == 12:
            end = datetime(year+1, 1, 1)
        else:
            end = datetime(year, month+1, 1)

        total_created = len(session.exec(select(Task).where(Task.created_at >= start, Task.created_at < end)).all())
        total_completed = len(session.exec(
            select(Task).where(
                Task.completed == True,
                Task.completed_at != None,
                Task.completed_at >= start,
                Task.completed_at < end
            )
        ).all())
        total_overdue = len(session.exec(
            select(Task).where(
                Task.due_at != None,
                Task.due_at < end,
                Task.completed == False,
                Task.created_at < end
            )
        ).all())
        reminders_sent = len(session.exec(
            select(Task).where(
                Task.reminder_sent == True,
                Task.created_at >= start,
                Task.created_at < end
            )
        ).all())
        results.append({
            "month": month,
            "month_name": calendar.month_name[month],
            "total_created": total_created,
            "total_completed": total_completed,
            "total_overdue": total_overdue,
            "reminders_sent": reminders_sent
        })
    return {"year": year, "monthly": results}
