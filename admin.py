# admin.py - corrected and cleaned
import maskpass
from datetime import datetime
from tabulate import tabulate

ADMIN_CREDENTIALS = {"username":"admin","password":"admin123"}

def admin_login():
    print("=== Admin Login ===")
    username = input("Username: ").strip()
    password = maskpass.askpass(prompt="Password: ", mask="*")
    return username == ADMIN_CREDENTIALS["username"] and password == ADMIN_CREDENTIALS["password"]

def admin_menu(db):
    while True:
        print("\n=== ADMIN MENU ===")
        print("1. Manage Users")
        print("2. Manage Quizzes")
        print("3. View Attempts / Analytics")
        print("4. Manage Resources")
        print("5. Configurations")
        print("6. View Feedback")
        print("0. Back")
        ch = input("Choice: ").strip()
        if ch == "1":
            manage_users(db)
        elif ch == "2":
            manage_quizzes(db)
        elif ch == "3":
            view_attempts_stats(db)
        elif ch == "4":
            manage_resources(db)
        elif ch == "5":
            manage_config(db)
        elif ch == "6":
            view_feedback(db)
        elif ch == "0":
            break
        else:
            print("Invalid.")

def manage_users(db):
    while True:
        print("\n-- Manage Users --")
        print("1. List users")
        print("2. Approve user")
        print("3. Delete user")
        print("0. Back")
        c = input("Choose: ").strip()
        if c == "1":
            users = list(db.users.find({}))
            rows = [[str(u.get('_id')), u.get('name'), u.get('username'), u.get('approved', False)] for u in users]
            print(tabulate(rows, headers=["_id","name","username","approved"]))
        elif c == "2":
            uid = input("User _id to approve: ").strip()
            try:
                db.users.update_one({"_id": uid}, {"$set": {"approved": True}})
                print("Approved (if existed).")
            except Exception:
                print("Invalid id.")
        elif c == "3":
            uid = input("User _id to delete: ").strip()
            try:
                db.users.delete_one({"_id": uid})
                print("Deleted (if existed).")
            except Exception:
                print("Invalid id.")
        elif c == "0":
            break
        else:
            print("Invalid.")

def manage_quizzes(db):
    while True:
        print("\n-- Manage Quizzes --")
        print("1. List quizzes")
        print("2. Create quiz")
        print("3. Edit quiz")
        print("4. Delete quiz")
        print("0. Back")
        c = input("Choose: ").strip()
        if c == "1":
            list_quizzes(db)
        elif c == "2":
            create_quiz(db)
        elif c == "3":
            edit_quiz(db)
        elif c == "4":
            qid = input("Quiz _id to delete: ").strip()
            try:
                db.quizzes.delete_one({"_id": qid})
                print("Deleted (if existed).")
            except Exception:
                print("Invalid id.")
        elif c == "0":
            break
        else:
            print("Invalid.")

def list_quizzes(db):
    qs = list(db.quizzes.find({}))
    rows = []
    for q in qs:
        rows.append([str(q.get('_id')), q.get('title'), q.get('language'), q.get('difficulty'), len(q.get('questions', []))])
    print(tabulate(rows, headers=["_id","title","language","difficulty","#questions"]))


def create_quiz(db):
    language = input("Language: ").strip()
    title = input("Title: ").strip()
    difficulty = input("Difficulty (easy/medium/hard): ").strip() or "medium"
    try:
        time_limit = int(input("Time limit in seconds (0 for none): ").strip() or 0)
    except Exception:
        time_limit = 0
    questions = []
    print("Enter questions. Type 'done' when finished.")
    while True:
        q = input("Question text (or 'done'): ").strip()
        if q.lower() == 'done' or not q:
            break
        choices = [c.strip() for c in input("Comma-separated choices: ").split(',') if c.strip()]
        if not choices:
            print("At least one choice required.")
            continue
        ans = input("Correct answer (enter exact text or 0-based index): ").strip()
        # Determine answer index
        answer_index = None
        if ans.isdigit():
            idx = int(ans)
            if 0 <= idx < len(choices):
                answer_index = idx
        else:
            if ans in choices:
                answer_index = choices.index(ans)
        if answer_index is None:
            print("Could not parse correct answer. Defaulting to index 0.")
            answer_index = 0
        try:
            points = int(input("Points for this question (default 1): ").strip() or 1)
        except Exception:
            points = 1
        questions.append({"q": q, "choices": choices, "answer": answer_index, "points": points})

    quiz = {"language": language, "title": title, "difficulty": difficulty, "time_limit": time_limit, "questions": questions, "created_at": datetime.utcnow()}
    db.quizzes.insert_one(quiz)
    print("Quiz created.")


def edit_quiz(db):
    list_quizzes(db)
    qid = input("Enter quiz _id to edit: ").strip()
    try:
        q = db.quizzes.find_one({"_id": qid})
    except Exception:
        print("Invalid id.")
        return
    if not q:
        print("Not found.")
        return
    print("Leave fields blank to keep current value.")
    title = input(f"Title [{q.get('title')}]: ").strip() or q.get('title')
    lang = input(f"Language [{q.get('language')}]: ").strip() or q.get('language')
    diff = input(f"Difficulty [{q.get('difficulty')}]: ").strip() or q.get('difficulty')
    db.quizzes.update_one({"_id": q['_id']}, {"$set": {"title": title, "language": lang, "difficulty": diff}})
    print("Updated basic quiz info.")


def view_attempts_stats(db):
    # Example simple stats: average score per quiz
    try:
        pipeline = [
            {"$group": {"_id": "$quiz_id", "avg_score": {"$avg": "$score"}, "count": {"$sum": 1}}},
            {"$sort": {"avg_score": -1}}
        ]
        res = list(db.attempts.aggregate(pipeline))
        if not res:
            print("No attempts yet.")
            return
        for r in res:
            print(str(r.get("_id")), "avg:", round(r.get("avg_score",0),2), "count:", r.get("count"))
    except Exception as e:
        print("No attempt stats available.", e)


def manage_resources(db):
    while True:
        print("\n-- Resources --")
        print("1. Add resource")
        print("2. List resources")
        print("3. Delete resource")
        print("0. Back")
        c = input("Choose: ").strip()
        if c == "1":
            lang = input("Language: ").strip()
            title = input("Title: ").strip()
            url = input("URL or path: ").strip()
            notes = input("Notes (optional): ").strip()
            db.resources.insert_one({"language": lang, "title": title, "url": url, "notes": notes, "created_at": datetime.utcnow()})
            print("Added.")
        elif c == "2":
            res = list(db.resources.find({}))
            for r in res:
                print(r.get("_id"), r.get("language"), r.get("title"), r.get("url"))
        elif c == "3":
            rid = input("resource _id to delete: ").strip()
            try:
                db.resources.delete_one({"_id": rid})
                print("Deleted if existed.")
            except Exception:
                print("Invalid id.")
        elif c == "0":
            break
        else:
            print("Invalid.")


def manage_config(db):
    cfg = db.config.find_one({}) or {}
    print("Current config:", cfg)
    try:
        retake = int(input("retake_limit (int): ").strip() or cfg.get("retake_limit", 3))
    except Exception:
        retake = cfg.get("retake_limit", 3)
    try:
        ratio = float(input("min_submission_ratio_for_flag (0-1): ").strip() or cfg.get("min_submission_ratio_for_flag", 0.2))
    except Exception:
        ratio = cfg.get("min_submission_ratio_for_flag", 0.2)
    db.config.update_one({}, {"$set": {"retake_limit": retake, "min_submission_ratio_for_flag": ratio}}, upsert=True)
    print("Saved.")


def view_feedback(db):
    feedbacks = list(db.feedback.find({}))
    if not feedbacks:
        print("No feedback yet.")
        return
    rows = [[str(f.get("_id")), str(f.get("user_id")), str(f.get("quiz_id")), f.get("text"), f.get("created_at")] for f in feedbacks]
    print(tabulate(rows, headers=["_id","user_id","quiz_id","text","created_at"]))


if __name__ == '__main__':
    print("This module contains admin helper functions. Import and call admin.admin_menu(db).")
