# seed.py - populate sample data for local testing
from db import get_db
from datetime import datetime

def seed():
    db = get_db()
    # clear collections for repeatable seed
    db.users.delete_many({})
    db.quizzes.delete_many({})
    db.resources.delete_many({})
    db.attempts.delete_many({})
    db.feedback.delete_many({})
    db.config.delete_many({})

    # Insert default config
    db.config.insert_one({
        "retake_limit": 3,
        "min_submission_ratio_for_flag": 0.2,
        "difficulty_levels": ["easy", "medium", "hard"],
        "created_at": datetime.utcnow()
    })

    # Demo user (needs admin approval)
    db.users.insert_one({
        "name": "Demo User",
        "username": "demo",
        "email": "demo@example.com",
        "password": "demo",
        "approved": True,
        "created_at": datetime.utcnow()
    })

    quizzes = [
        {
            "language": "python",
            "title": "Intro to Python",
            "difficulty": "easy",
            "time_limit": 0,
            "questions": [
                {"q": "What is print() used for?", "choices": ["Output text", "Input text"], "answer": 0, "points": 1},
                {"q": "Which keyword defines a function?", "choices": ["def","func"], "answer": 0, "points": 1}
            ],
            "created_at": datetime.utcnow()
        }
    ]

    db.quizzes.insert_many(quizzes)
    print("Database seeded with sample data.")

if __name__ == '__main__':
    seed()
