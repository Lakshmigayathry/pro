# Programming Language Quiz Platform (CLI prototype)

## Overview
This is a simple command-line prototype of a programming-language quiz learning platform.
It uses Python for the CLI and MongoDB for storage.

## Files
- `db.py`           : MongoDB connection helper
- `main.py`         : Entry point
- `admin.py`        : Admin console (manage users, quizzes, resources, basic analytics)
- `user.py`         : User registration/login and user menu
- `quiz.py`         : Quiz-taking, attempts and results
- `requirements.txt`: Python dependencies

## Quick setup (Windows / Command Prompt)
1. Install Python 3.8+ from https://python.org
2. Install MongoDB Community Edition and start the `mongod` service, or use MongoDB Atlas and get a connection URI.
3. Open a command prompt and navigate to the project folder.
4. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
5. If you use Atlas, edit `db.py` and replace the default `uri="mongodb://localhost:27017"` with your Atlas URI.
6. Run the program:
   ```
   python main.py
   ```

## Default admin credentials
- username: `admin`
- password: `admin123`

## Flow
- Admin logs in and approves users, creates quizzes and resources.
- Users register (they must be approved by admin), login, take quizzes and view resources.
- Attempts are recorded in the `attempts` collection; admin can view some analytics and malpractice flags.

## Notes & next steps
- This is a prototype to run locally. For deployment and production use:
  - Use hashed passwords (bcrypt).
  - Add proper authentication and role checks.
  - Add a web frontend (Flask / FastAPI + React) if desired.
  - Improve malpractice detection and rate limiting.
