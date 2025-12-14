import streamlit as st
import requests
from datetime import datetime

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="📝 Todo App", page_icon="📝", layout="wide")
st.title("📝 Todo App")

# --- Initialize tasks in session state ---
if "tasks" not in st.session_state:
    st.session_state.tasks = []

# --- Create Task ---
with st.expander("➕ Create a new task", expanded=True):
    task_title = st.text_input("Title")
    task_desc = st.text_area("Description")
    task_due = st.date_input("Due date (optional)")
    if st.button("Create Task"):
        payload = {"title": task_title, "description": task_desc}
        if task_due:
            payload["due_at"] = str(task_due)
        r = requests.post(f"{API_URL}/tasks", json=payload)
        if r.status_code == 200:
            st.success(f"Task '{task_title}' created successfully!")
            st.session_state.tasks.append(r.json())
            st.session_state["rerun"] = not st.session_state.get("rerun", False)

st.divider()

# --- Load Tasks button ---
if st.button("🔄 Load Tasks"):
    r = requests.get(f"{API_URL}/tasks")
    if r.status_code == 200:
        st.session_state.tasks = r.json()
        st.session_state["rerun"] = not st.session_state.get("rerun", False)
    else:
        st.error("Failed to load tasks")

tasks = st.session_state.tasks

if not tasks:
    st.info("No tasks available.")
else:
    st.write(f"### Total Tasks: {len(tasks)}")

    for index, task in enumerate(tasks):
        cols = st.columns([6, 1, 1, 1])
        status = "✅ Completed" if task["completed"] else "🕒 Pending"
        reminder = "🔔 Reminder sent" if task["reminder_sent"] else ""
        due = f"⏳ Due: {task['due_at']}" if task["due_at"] else ""
        desc = task["description"] if task["description"] else ""
        cols[0].markdown(f"**{task['title']}** — {status} {reminder} {due}")


        # Complete button
        if not task["completed"]:
            if cols[1].button("✅ Complete", key=f"complete-{task['id']}-{index}"):
                r = requests.patch(f"{API_URL}/tasks/{task['id']}", json={"completed": True})
                if r.status_code == 200:
                    st.success(f"Task '{task['title']}' marked completed!")
                    task["completed"] = True
                    st.session_state["rerun"] = not st.session_state.get("rerun", False)

        # Delete button
        if cols[2].button("🗑 Delete", key=f"delete-{task['id']}-{index}"):
            r = requests.delete(f"{API_URL}/tasks/{task['id']}")
            if r.status_code == 200:
                st.success(f"Task '{task['title']}' deleted!")
                st.session_state.tasks = [t for t in st.session_state.tasks if t["id"] != task["id"]]
                st.session_state["rerun"] = not st.session_state.get("rerun", False)

        # View details button
        if cols[3].button("🔍 View Details", key=f"view-{task['id']}-{index}"):
            with st.expander(f"Details of '{task['title']}'", expanded=True):
                st.write(f"**Title:** {task['title']}")
                st.write(f"**Description:** {task['description'] or '—'}")
                st.write(f"**Status:** {status}")
                st.write(f"**Reminder sent:** {task['reminder_sent']}")
                st.write(f"**Due date:** {task['due_at'] or '—'}")
                st.write(f"**Created at:** {task['created_at']}")
                st.write(f"**Completed at:** {task['completed_at'] or '—'}")
                st.write(f"**Owner ID:** {task['owner_id'] or '—'}")


# --- View Monthly Stats ---
st.divider()
if st.button("📊 View Monthly Stats"):
    r = requests.get(f"{API_URL}/stats/monthly")

    if r.status_code == 200:
        stats = r.json()["monthly"]
        months = [m["month_name"] for m in stats]
        created = [m["total_created"] for m in stats]
        completed = [m["total_completed"] for m in stats]
        overdue = [m["total_overdue"] for m in stats]
        reminders = [m["reminders_sent"] for m in stats]

        import pandas as pd
        df = pd.DataFrame({
            "Month": months,
            "Created": created,
            "Completed": completed,
            "Overdue": overdue,
            "Reminders Sent": reminders
        }).set_index("Month")

        st.bar_chart(df)