# QuietSpace WebDev Finals Project

QuietSpace is a small social media app built from the midterm HTML, CSS, and JavaScript pages. The finals version connects those pages to a FastAPI backend and a SQLite database.

## Features

- Create an account and log in
- Passwords are stored as salted hashes
- Logged-in users can create posts
- Everyone can see the public feed
- Each logged-in user can see their own posts on their profile
- API documentation is available at `/docs`

## Run the project

Install Python 3, then open a terminal in this project folder. Create and activate a virtual environment (recommended), then install the backend packages:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000` for the website and `http://127.0.0.1:8000/docs` for the interactive API documentation. Keep the terminal running while using the site. Stop the server with Ctrl+C.

If PowerShell blocks virtual environment activation, run `python -m pip install -r backend\requirements.txt` and then `python -m uvicorn backend.main:app --reload` instead.

## Simple API list

| Method | Path | What it does | Login needed? |
| --- | --- | --- | --- |
| POST | `/api/signup` | Creates an account | No |
| POST | `/api/login` | Checks login and returns a token | No |
| GET | `/api/me` | Returns the current account | Yes |
| GET | `/api/posts` | Lists public posts | No |
| POST | `/api/posts` | Creates a post for the signed-in user | Yes |
| GET | `/api/my-posts` | Lists the signed-in user's posts | Yes |

The frontend keeps the login token in browser local storage for this class project. Do not use the included development secret or this demo setup for a public production service.
