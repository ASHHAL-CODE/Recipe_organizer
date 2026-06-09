AMI'S KITCHEN — HOSTING GUIDE
==============================

HOW IT WORKS:
- Everyone registers their own account
- Each user sees ONLY their own recipes
- Data saved in /data/ folder as JSON files (no database needed)

RUN LOCALLY:
  pip install -r requirements.txt
  python app.py
  Open: http://localhost:5000

HOST ON RENDER (free):
  1. Push this folder to GitHub
  2. Go to render.com → New Web Service
  3. Connect your repo
  4. Build command:  pip install -r requirements.txt
  5. Start command:  gunicorn app:app
  6. Share the URL!

IMPORTANT before hosting:
  Change secret_key in app.py to something random:
  app.secret_key = 'your_own_random_string_here'
