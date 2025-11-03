# user.py - corrected and cleaned
import maskpass
from tabulate import tabulate
from datetime import datetime

def register(db):
    print("=== Register ===")
    name = input("Name: ").strip()
    username = input("Username: ").strip()
    if db.users.find_one({"username": username}):
        print("Username exists.")
        return
    email = input("Email: ").strip()
    password = maskpass.askpass(prompt="Password: ", mask="*")
    user = {"name": name, "username": username, "email": email, "password": password, "approved": False, "created_at": datetime.utcnow()}
    db.users.insert_one(user)
    print("Registered. Waiting for admin approval.")

def user_login(db):
    print("=== User Login ===")
    username = input("Username: ").strip().lower()
    password = maskpass.askpass(prompt="Password: ", mask="*").strip()

    # Try finding by username only first
    u = db.users.find_one({"username": username})
    if not u:
        print("No such user.")
        return None

    # Compare password
    if u.get("password") != password:
        print("Incorrect password.")
        return None

    # Check approval status
    if not u.get("approved", False):
        print("User not yet approved by admin.")
        return None

    print(f"Welcome {u.get('name')}!")
    return u

def user_menu(db, user):
    while True:
        print("\n=== USER MENU ===")
        print("1. Take quiz")
        print("2. View attempts")
        print("3. View resources")
        print("4. Submit feedback")
        print("0. Logout")
        ch = input("Choice: ").strip()
        if ch == "1":
            from quiz import take_quiz_for_user
            take_quiz_for_user(db, user)
        elif ch == "2":
            view_attempts(db, user)
        elif ch == "3":
            view_learning_resources(db)
        elif ch == "4":
            submit_feedback(db, user)
        elif ch == "0":
            break
        else:
            print("Invalid.")

def view_attempts(db, user):
    attempts = list(db.attempts.find({"user_id": user["_id"]}))
    if not attempts:
        print("No attempts yet.")
        return
    rows = [[str(a.get("_id")), str(a.get("quiz_id")), a.get("score"), a.get("duration_seconds"), a.get("created_at")] for a in attempts]
    # Fix: previous line accidentally had mismatched parentheses - corrected.
    # However to avoid syntax issues, reconstruct rows properly below
    rows = []
    for a in attempts:
        rows.append([str(a.get("_id")), str(a.get("quiz_id")), a.get("score"), a.get("duration_seconds"), a.get("created_at")])
    print(tabulate(rows, headers=["_id","quiz_id","score","duration","when"]))


def submit_feedback(db, user):
    quiz_id = input("Optional quiz _id (or blank): ").strip() or None
    if quiz_id:
        try:
            quiz_id = quiz_id
        except Exception:
            quiz_id = None
    text = input("Your feedback: ").strip()
    db.feedback.insert_one({"user_id": user["_id"], "quiz_id": quiz_id, "text": text, "created_at": datetime.utcnow()})
    print("Thanks for feedback.")


def view_learning_resources(db):
    lang = input("Which language? ").strip()
    resources = list(db.resources.find({"language": lang}))
    if not resources:
        print("No resources found.")
    else:
        for r in resources:
            print("-", r.get("title"), r.get("url"))

if __name__ == '__main__':
    print("This module contains user functions (register/login/menu). Import and call from main.")
