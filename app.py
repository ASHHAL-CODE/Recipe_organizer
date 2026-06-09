from flask import Flask, render_template, request, redirect, url_for, flash, session
import os
import json
import requests
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = 'amiskitchen_super_secret_2024'

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static/uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

USERS_FILE = os.path.join(DATA_DIR, 'users.json')

# ─── JSON HELPERS ─────────────────────────────────────────
def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, 'r') as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=2)

def get_user_file(username):
    return os.path.join(DATA_DIR, f'{username}_recipes.json')

def load_recipes(username):
    path = get_user_file(username)
    if not os.path.exists(path):
        return []
    with open(path, 'r') as f:
        return json.load(f)

def save_recipes(username, recipes):
    with open(get_user_file(username), 'w') as f:
        json.dump(recipes, f, indent=2)

def next_id(recipes):
    return max((r['id'] for r in recipes), default=0) + 1

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'username' not in session:
            flash('Please log in first.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ─── AUTH ─────────────────────────────────────────────────
@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'username' in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form['username'].strip().lower()
        password = request.form['password']
        if not username or not password:
            flash('Both fields are required.', 'error')
            return render_template('register.html')
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('register.html')
        users = load_users()
        if username in users:
            flash('Username already taken.', 'error')
            return render_template('register.html')
        users[username] = generate_password_hash(password)
        save_users(users)
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form['username'].strip().lower()
        password = request.form['password']
        users = load_users()
        if username in users and check_password_hash(users[username], password):
            session['username'] = username
            flash(f'Welcome back, {username}!', 'success')
            return redirect(url_for('index'))
        flash('Invalid username or password.', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))

# ─── RECIPES ──────────────────────────────────────────────
@app.route('/', methods=['GET', 'POST'])
@login_required
def index():
    username = session['username']
    if request.method == 'POST':
        recipes = load_recipes(username)
        name = request.form['recipe_name']
        text = request.form['recipe_text']
        image_file = request.files['recipe_picture']
        filename = 'no_image.png'
        if image_file and image_file.filename != '' and allowed_file(image_file.filename):
            filename = image_file.filename
            image_file.save(os.path.join(UPLOAD_FOLDER, filename))
        recipes.append({'id': next_id(recipes), 'recipe_name': name, 'recipe_text': text, 'recipe_picture': filename})
        save_recipes(username, recipes)
        flash('Recipe added!', 'success')
        return redirect(url_for('index'))

    search = request.args.get('search', '')
    recipes = load_recipes(username)
    if search:
        recipes = [r for r in recipes if search.lower() in r['recipe_name'].lower()]
    return render_template('index.html', recipes=recipes, search=search)

@app.route('/delete-recipe/<int:id>')
@login_required
def delete_recipe(id):
    username = session['username']
    recipes = load_recipes(username)
    recipes = [r for r in recipes if r['id'] != id]
    save_recipes(username, recipes)
    flash('Recipe deleted.', 'info')
    return redirect(url_for('index'))

@app.route('/update-recipe/<int:id>', methods=['GET', 'POST'])
@login_required
def update_recipe(id):
    username = session['username']
    recipes = load_recipes(username)
    recipe = next((r for r in recipes if r['id'] == id), None)
    if not recipe:
        flash('Recipe not found.', 'error')
        return redirect(url_for('index'))
    if request.method == 'POST':
        recipe['recipe_name'] = request.form['recipe_name']
        recipe['recipe_text'] = request.form['recipe_text']
        image_file = request.files['recipe_picture']
        if image_file and image_file.filename != '' and allowed_file(image_file.filename):
            filename = image_file.filename
            image_file.save(os.path.join(UPLOAD_FOLDER, filename))
            recipe['recipe_picture'] = filename
        save_recipes(username, recipes)
        flash('Recipe updated!', 'success')
        return redirect(url_for('index'))
    return render_template('update.html', recipe=recipe)

@app.route('/search-online')
@login_required
def search_online():
    query = request.args.get('q', '').strip()
    meals = []
    error = None
    if query:
        try:
            resp = requests.get(f'https://www.themealdb.com/api/json/v1/1/search.php?s={query}', timeout=5)
            data = resp.json()
            raw_meals = data.get('meals') or []
            for m in raw_meals:
                ingredients = []
                for i in range(1, 21):
                    ing = m.get(f'strIngredient{i}', '').strip()
                    measure = m.get(f'strMeasure{i}', '').strip()
                    if ing:
                        ingredients.append(f'{measure} {ing}'.strip())
                meals.append({
                    'id': m['idMeal'], 'name': m['strMeal'],
                    'category': m.get('strCategory', ''), 'area': m.get('strArea', ''),
                    'image': m.get('strMealThumb', ''), 'instructions': m.get('strInstructions', ''),
                    'ingredients': ingredients, 'youtube': m.get('strYoutube', ''),
                })
        except Exception:
            error = 'Could not reach TheMealDB. Check your internet connection.'
    return render_template('search_online.html', meals=meals, query=query, error=error)

@app.route('/save-online', methods=['POST'])
@login_required
def save_online():
    username = session['username']
    recipes = load_recipes(username)
    name = request.form['recipe_name']
    text = request.form['recipe_text']
    image = request.form.get('recipe_picture', 'no_image.png')
    recipes.append({'id': next_id(recipes), 'recipe_name': name, 'recipe_text': text, 'recipe_picture': image})
    save_recipes(username, recipes)
    flash(f'"{name}" saved to your kitchen!', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
