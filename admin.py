# admin.py - final PostgreSQL-compatible version
import maskpass
from datetime import datetime
from tabulate import tabulate

ADMIN_CREDENTIALS = {"username": "admin", "password": "admin123"}

# -----------------------
# ADMIN LOGIN
# -----------------------
def admin_login():
    print("=== Admin Login ===")
    username = input("Username: ").strip()
    password = maskpass.askpass(prompt="Password: ", mask="*")
    return (
        username == ADMIN_CREDENTIALS["username"]
        and password == ADMIN_CREDENTIALS["password"]
    )

# -----------------------
# ADMIN MENU
# -----------------------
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
            print("Invalid choice.")

# -----------------------
# MANAGE USERS
# -----------------------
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
            if not users:
                print("No users found.")
            else:
                rows = [
                    [str(u.get("_id")), u.get("name"), u.get("username"), u.get("approved", False)]
                    for u in users
                ]
                print(tabulate(rows, headers=["_id", "name", "username", "approved"]))

        elif c == "2":
            uid = input("User _id to approve: ").strip()
            db.users.update_one({"_id": uid}, {"$set": {"approved": True}})
            print("✅ User approved (if existed).")

        elif c == "3":
            uid = input("User _id to delete: ").strip()
            db.users.delete_many({"_id": uid})
            print("✅ User deleted (if existed).")

        elif c == "0":
            break
        else:
            print("Invalid choice.")

# -----------------------
# QUIZ MANAGEMENT
# -----------------------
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
            delete_quiz(db)
        elif c == "0":
            break
        else:
            print("Invalid choice.")

def list_quizzes(db):
    quizzes = list(db.quizzes.find({}))  # fresh fetch from DB each time
    if not quizzes:
        print("No quizzes found.")
        return

    print(f"{'_id':<5} {'title':<15} {'language':<10} {'difficulty':<10} {'#questions':<10}")
    print("-" * 55)
    for q in quizzes:
        print(f"{q['_id']:<5} {q.get('title',''):<15} {q.get('language',''):<10} {q.get('difficulty',''):<10} {len(q.get('questions', [])):<10}")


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
        if q.lower() == "done":
            break
        choices = [c.strip() for c in input("Comma-separated choices: ").split(",") if c.strip()]
        ans = input("Correct answer (index or text): ").strip()
        if ans.isdigit():
            ans_index = int(ans)
        else:
            ans_index = choices.index(ans) if ans in choices else 0
        questions.append({"q": q, "choices": choices, "answer": ans_index, "points": 1})

    quiz = {
        "language": language,
        "title": title,
        "difficulty": difficulty,
        "time_limit": time_limit,
        "questions": questions,
        "created_at": datetime.utcnow().isoformat(),
    }
    db.quizzes.insert_one(quiz)
    print("✅ Quiz created successfully.")

def edit_quiz(db):
    list_quizzes(db)
    qid = input("Enter quiz _id to edit: ").strip()
    q = db.quizzes.find_one({"_id": qid})
    if not q:
        print("❌ Quiz not found.")
        return
    title = input(f"New title [{q.get('title')}]: ").strip() or q.get("title")
    db.quizzes.update_one({"_id": qid}, {"$set": {"title": title}})
    print("✅ Updated quiz title.")

def delete_quiz(db):
    list_quizzes(db)
    qid = input("Quiz _id to delete: ").strip()
    db.quizzes.delete_many({"_id": qid})
    print("✅ Quiz deleted (if existed).")

# -----------------------
# VIEW ATTEMPTS / ANALYTICS (NO aggregate)
# -----------------------
def view_attempts_stats(db):
    attempts = list(db.attempts.find({}))
    if not attempts:
        print("No attempts yet.")
        return

    stats = {}
    for a in attempts:
        qid = a.get("quiz_id")
        score = a.get("score", 0)
        stats.setdefault(qid, {"total": 0, "count": 0})
        stats[qid]["total"] += score
        stats[qid]["count"] += 1

    rows = []
    for qid, s in stats.items():
        avg = round(s["total"] / s["count"], 2)
        rows.append([qid, avg, s["count"]])
    print(tabulate(rows, headers=["Quiz ID", "Average Score", "Attempts Count"]))

# -----------------------
# RESOURCES / CONFIG / FEEDBACK
# -----------------------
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
            url = input("URL: ").strip()
            db.resources.insert_one({
                "language": lang,
                "title": title,
                "url": url,
                "created_at": datetime.utcnow().isoformat()
            })
            print("✅ Resource added.")
        elif c == "2":
            res = list(db.resources.find({}))
            if not res:
                print("No resources found.")
            else:
                print(tabulate([[r["_id"], r["language"], r["title"], r["url"]] for r in res],
                               headers=["_id", "language", "title", "url"]))
        elif c == "3":
            rid = input("Resource _id: ").strip()
            db.resources.delete_many({"_id": rid})
            print("✅ Resource deleted.")
        elif c == "0":
            break

def manage_config(db):
    cfg = db.config.find_one({}) or {}
    print("Current config:", cfg)
    retake = int(input("Retake limit: ").strip() or cfg.get("retake_limit", 3))
    ratio = float(input("Min submission ratio (0-1): ").strip() or cfg.get("min_submission_ratio_for_flag", 0.2))
    db.config.update_one({}, {"$set": {"retake_limit": retake, "min_submission_ratio_for_flag": ratio}}, upsert=True)
    print("✅ Config saved.")

def view_feedback(db):
    feedbacks = list(db.feedback.find({}))
    if not feedbacks:
        print("No feedback yet.")
        return
    print(tabulate([[f["_id"], f["user_id"], f["quiz_id"], f["text"], f["created_at"]] for f in feedbacks],
                   headers=["_id", "user_id", "quiz_id", "text", "created_at"]))

if __name__ == "__main__":
    print("This module should be imported and used from main.py.")
