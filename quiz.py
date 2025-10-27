# quiz.py - corrected and cleaned
from datetime import datetime
import time
import admin as admin_mod
import user as user_mod

def quiz_entry(db):
    """Unified entry point for Quiz Module only"""
    while True:
        print("\n=== QUIZ MODULE LOGIN ===")
        print("1. Admin Login")
        print("2. User Login")
        print("0. Exit")
        choice = input("Choose: ").strip()
        if choice == "1":
            if admin_mod.admin_login():
                quiz_admin_menu(db)
        elif choice == "2":
            u = user_mod.user_login(db)
            if u:
                user_mod.user_menu(db, u)
        elif choice == "0":
            break
        else:
            print("Invalid.")

def quiz_admin_menu(db):
    while True:
        print("\n-- Quiz Admin --")
        print("1. List quizzes")
        print("2. Create quiz (admin)")
        print("3. Edit quiz")
        print("4. Delete quiz")
        print("0. Back")
        c = input("Choice: ").strip()
        if c == "1":
            admin_mod.list_quizzes(db)
        elif c == "2":
            admin_mod.create_quiz(db)
        elif c == "3":
            admin_mod.edit_quiz(db)
        elif c == "4":
            qid = input("Quiz _id to delete: ").strip()
            try:
                db.quizzes.delete_one({"_id": qid})
                print("Deleted if existed.")
            except Exception:
                print("Invalid id.")
        elif c == "0":
            break
        else:
            print("Invalid.")

def take_quiz_for_user(db, user):
    list_quizzes = list(db.quizzes.find({}))
    if not list_quizzes:
        print("No quizzes available.")
        return
    rows = [[str(q.get("_id")), q.get("title"), q.get("language"), q.get("difficulty"), len(q.get("questions", []))] for q in list_quizzes]
    for r in rows:
        print(r)
    qid = input("Enter quiz _id: ").strip()
    try:
        quiz = db.quizzes.find_one({"_id": qid})
    except Exception:
        print("Invalid id.")
        return
    if not quiz:
        print("Quiz not found.")
        return
    print("Starting quiz:", quiz.get('title'))

    start = time.time()
    score = 0
    for q in quiz.get("questions", []):
        print("\nQuestion:", q.get("q"))
        choices = q.get("choices", [])
        for i, ch in enumerate(choices):
            print(f"{i}. {ch}")
        ans = input("Your answer (index or exact text): ").strip()
        correct_idx = q.get("answer", 0)
        chosen_idx = None
        if ans.isdigit():
            chosen_idx = int(ans)
        else:
            if ans in choices:
                chosen_idx = choices.index(ans)
        if chosen_idx == correct_idx:
            score += q.get("points", 1)
    end = time.time()
    duration = int(end - start)
    ip = input("Enter your IP/address (optional, leave blank for 127.0.0.1): ").strip() or "127.0.0.1"
    attempt = {"user_id": user["_id"], "quiz_id": quiz["_id"], "score": score, "duration_seconds": duration, "created_at": datetime.utcnow(), "ip": ip}
    db.attempts.insert_one(attempt)
    print("Finished. Score:", score, "Duration(s):", duration)

def view_results(db, user):
    attempts = list(db.attempts.find({"user_id": user["_id"]}))
    if not attempts:
        print("No attempts yet.")
        return
    for a in attempts:
        print("Quiz:", a.get("quiz_id"), "Score:", a.get("score"), "Duration:", a.get("duration_seconds"), "When:", a.get("created_at"))

def view_learning_resources(db):
    lang = input("Which language? ").strip()
    resources = list(db.resources.find({"language": lang}))
    if not resources:
        print("No resources found.")
    else:
        for r in resources:
            print("-", r.get("title"), r.get("url"))

if __name__ == '__main__':
    from db import get_db
    db = get_db()
    quiz_entry(db)
