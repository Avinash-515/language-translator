from flask import Flask, render_template, request, redirect, url_for, jsonify, session, flash
from models import db, Announcement, User
from deep_translator import GoogleTranslator
import urllib.parse

app = Flask(__name__)

app.secret_key = 'your_secret_key'  # Change this to a secure random value

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///announcements.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()


# User registration
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        preferred_language = request.form['preferred_language']
        if User.query.filter_by(username=username).first():
            flash('Username already exists')
            return redirect(url_for('register'))
        user = User(username=username, preferred_language=preferred_language)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))
    return render_template('register.html')

# User login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash('Login successful!')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password')
            return redirect(url_for('login'))
    return render_template('login.html')

# User logout
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.')
    return redirect(url_for('login'))

# Home page - input announcement (requires login)
@app.route("/", methods=["GET", "POST"])
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == "POST":
        content = request.form["content"]
        user = User.query.get(session['user_id'])
        language = user.preferred_language if user else request.form["language"]
        translated = GoogleTranslator(source='auto', target=language).translate(content)
        new_announcement = Announcement(content=content, language=language, translated=translated, user_id=session['user_id'])
        db.session.add(new_announcement)
        db.session.commit()
        session['new_announcement'] = translated
        print(f"Notification sent to {language} users")  # simulate
        return redirect(url_for("archive"))
    return render_template("index.html")

# Archive of announcements
@app.route("/archive")
def archive():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    admin = User.query.filter_by(username='admin').first()
    admin_announcements = []
    if admin:
        admin_anns = Announcement.query.filter_by(user_id=admin.id).all()
        for ann in admin_anns:
            translated = GoogleTranslator(source='auto', target=user.preferred_language).translate(ann.content)
            # Add admin username for template
            ann.translated = translated
            ann.is_admin = True
            admin_announcements.append(ann)
    user_announcements = Announcement.query.filter_by(user_id=session['user_id']).all()
    for ann in user_announcements:
        ann.is_admin = False
    all_announcements = admin_announcements + user_announcements
    new_announcement = session.pop('new_announcement', None)
    return render_template("archive.html", announcements=all_announcements, new_announcement=new_announcement)

# Feedback API
@app.route("/feedback/<int:announcement_id>", methods=["POST"])
def feedback(announcement_id):
    if request.method == "POST":
        feedback_value = int(request.form.get("feedback", 0))
        ann = Announcement.query.get(announcement_id)
        if ann and ann.user_id == session.get('user_id'):
            ann.feedback = feedback_value
            db.session.commit()
            return redirect(url_for("archive"))
        return "Announcement not found or unauthorized", 404
    else:
        return "Invalid method", 405

if __name__ == "__main__":
    app.run(debug=True, port=5000)
