# scheduler.py

from apscheduler.schedulers.background import BackgroundScheduler
task_scheduler = BackgroundScheduler()

# from scheduler import task_scheduler
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from sqlmodel import select
from models import Task, User
from database import engine
from email_utils import send_email
from sqlmodel import Session

load_dotenv()
LOOKAHEAD_MIN = int(os.getenv("REMINDER_LOOKAHEAD_MINUTES", "60"))

def check_and_send_reminders():
    now = datetime.utcnow()
    lookahead = now + timedelta(minutes=LOOKAHEAD_MIN)
    with Session(engine) as session:
        statement = select(Task).where(
            Task.reminder_at != None,
            Task.reminder_sent == False,
            Task.reminder_at <= lookahead
        )
        tasks = session.exec(statement).all()

        for task in tasks:
            # Get owner email
            owner = None
            if task.owner_id:
                owner = session.get(User, task.owner_id)
            to_email = owner.email if owner else None
            if not to_email:
                continue
            try:
                subject = f"Reminder: {task.title}"
                body = f"Task: {task.title}\n\n{task.description or ''}\n\nDue: {task.due_at}\n"
                send_email(to_email, subject, body)
                task.reminder_sent = True
                session.add(task)
                session.commit()
            except Exception as e:
                # optionally log
                print("Failed to send reminder for task", task.id, e)

scheduler = BackgroundScheduler()
scheduler.add_job(check_and_send_reminders, "interval", minutes=1)  # run every minute
