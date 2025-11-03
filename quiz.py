# quiz.py - corrected, cleaned, and improved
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
            print("Invalid choice. Please try again.")


def quiz_admin_menu(db):
    """Admin-side quiz management menu"""
    while True:
        print("\n-- Quiz Admin --")
        print("1. List quizzes")
        print("2. Create quiz")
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
            try:
                qid = int(input("Enter quiz _id to delete: ").strip())
                db.quizzes.delete_one({"_id": qid})
                print("Quiz deleted (if existed).")
            except ValueError:
                print("Invalid ID format. Please enter a number.")
            except Exception as e:
                print("Error deleting quiz:", e)

        elif c == "0":
            break

        else:
            print("Invalid choice. Try again.")


def take_quiz_for_user(db, user):
    """User takes a quiz"""
    list_quizzes = list(db.quizzes.find({}))
    if not list_quizzes:
        print("No quizzes available.")
        return

    print("\nAvailable Quizzes:")
    print("-" * 50)
    for q in list_quizzes:
        qid = q.get("_id")
        title = q.get("title", "Untitled")
        lang = q.get("language", "Unknown")
        diff = q.get("difficulty", "N/A")
        qcount = len(q.get("questions", []))
        print(f"[{qid}] {title} ({lang}, {diff}) - {qcount} question(s)")
    print("-" * 50)

    try:
        qid = int(input("Enter quiz _id: ").strip())
        quiz = db.quizzes.find_one({"_id": qid})
    except ValueError:
        print("Invalid ID format. Please enter a number.")
        return
    except Exception as e:
        print("Error fetching quiz:", e)
        return

    if not quiz:
        print("Quiz not found.")
        return

    print(f"\nStarting quiz: {quiz.get('title')}")
    score = 0
    start = time.time()

    for q in quiz.get("questions", []):
        print("\nQuestion:", q.get("q"))
        choices = q.get("choices", [])
        for i, ch in enumerate(choices):
            print(f"{i}. {ch}")

        ans = input("Your answer (index or text): ").strip()
        correct_idx = q.get("answer", 0)

        chosen_idx = None
        if ans.isdigit():
            chosen_idx = int(ans)
        elif ans in choices:
            chosen_idx = choices.index(ans)

        if chosen_idx == correct_idx:
            score += q.get("points", 1)

    duration = int(time.time() - start)
    ip = input("Enter your IP/address (optional, leave blank for 127.0.0.1): ").strip() or "127.0.0.1"

    attempt = {
        "user_id": user["_id"],
        "quiz_id": quiz["_id"],
        "score": score,
        "duration_seconds": duration,
        "created_at": datetime.utcnow(),
        "ip": ip
    }

    db.attempts.insert_one(attempt)
    print("\n✅ Quiz finished!")
    print(f"Score: {score}")
    print(f"Time taken: {duration} seconds")


def view_results(db, user):
    """View previous quiz attempts"""
    attempts = list(db.attempts.find({"user_id": user["_id"]}))
    if not attempts:
        print("No quiz attempts found.")
        return

    print("\nYour Quiz Attempts:")
    print("-" * 50)
    for a in attempts:
        print(f"Quiz ID: {a.get('quiz_id')}")
        print(f"Score: {a.get('score')}")
        print(f"Duration: {a.get('duration_seconds')}s")
        print(f"Date: {a.get('created_at')}")
        print("-" * 50)


def view_learning_resources(db):
    """Fetch and show resources by language"""
    lang = input("Enter language name: ").strip()
    resources = list(db.resources.find({"language": lang}))
    if not resources:
        print(f"No resources found for '{lang}'.")
        return

    print(f"\nLearning Resources for {lang}:")
    for r in resources:
        print("-", r.get("title"), "-", r.get("url"))


if __name__ == '__main__':
    from db import get_db
    db = get_db()
    quiz_entry(db)
