from flask import Flask, render_template, request, redirect, session, url_for, g, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your_secret_key_here')
DATABASE = 'community_help.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    # Always initialize the DB if missing
    with app.app_context():
        db = get_db()
        with open('schema.sql', 'r') as f:
            db.executescript(f.read())
        db.commit()

def query_db(query, args=(), one=False):
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

def is_logged_in():
    return 'user_id' in session

def is_admin():
    return session.get('is_admin', 0) == 1

@app.context_processor
def inject_user():
    return dict(logged_in=is_logged_in(), username=session.get('username'), is_admin=is_admin())

@app.route('/')
def index():
    db = get_db()
    requests = db.execute('''
        SELECT r.*, u.username
        FROM requests r JOIN users u ON r.user_id = u.id
        ORDER BY r.created_at DESC
    ''').fetchall()
    return render_template('index.html', requests=requests)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if is_logged_in():
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        bio = request.form.get('bio', '').strip()
        contact_info = request.form.get('contact_info', '').strip()
        db = get_db()
        if not username or not password:
            flash('Username and password are required!', 'danger')
            return redirect(url_for('register'))
        existing_user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if existing_user:
            flash('User already exists', 'danger')
            return redirect(url_for('register'))
        hashed_pw = generate_password_hash(password)
        db.execute('INSERT INTO users (username, password, bio, contact_info) VALUES (?, ?, ?, ?)',
                   (username, hashed_pw, bio, contact_info))
        db.commit()
        flash('Registration successful. Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if is_logged_in():
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            # Safely set admin status; fallback to 0 if key missing
            session['is_admin'] = user['is_admin'] if 'is_admin' in user.keys() else 0
            flash('Logged in successfully.', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
            return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/post_request', methods=['GET', 'POST'])
def post_request():
    if not is_logged_in():
        return redirect(url_for('login'))
    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form['description'].strip()
        if not title or not description:
            flash('Title and description are required.', 'danger')
            return redirect(url_for('post_request'))
        db = get_db()
        db.execute('INSERT INTO requests (user_id, title, description) VALUES (?, ?, ?)',
                   (session['user_id'], title, description))
        db.commit()
        flash('Help request posted.', 'success')
        return redirect(url_for('index'))
    return render_template('post_request.html')

@app.route('/request/<int:request_id>')
def request_detail(request_id):
    db = get_db()
    req = db.execute('''
        SELECT r.*, u.username FROM requests r
        JOIN users u ON r.user_id = u.id
        WHERE r.id = ?
    ''', (request_id,)).fetchone()
    if req is None:
        flash('Request not found.', 'danger')
        return redirect(url_for('index'))
    volunteers = db.execute('''
        SELECT u.username FROM volunteers v
        JOIN users u ON v.user_id = u.id
        WHERE v.request_id = ?
    ''', (request_id,)).fetchall()
    user_has_volunteered = False
    if is_logged_in():
        user_has_volunteered = db.execute('''
            SELECT * FROM volunteers WHERE user_id = ? AND request_id = ?
        ''', (session['user_id'], request_id)).fetchone() is not None
    return render_template('request_detail.html', request=req, volunteers=volunteers, user_has_volunteered=user_has_volunteered)

@app.route('/volunteer/<int:request_id>', methods=['POST'])
def volunteer(request_id):
    if not is_logged_in():
        flash('You need to login to volunteer.', 'danger')
        return redirect(url_for('login'))
    db = get_db()
    req = db.execute('SELECT * FROM requests WHERE id = ?', (request_id,)).fetchone()
    if not req:
        flash('Help request does not exist.', 'danger')
        return redirect(url_for('index'))
    exist = db.execute('SELECT * FROM volunteers WHERE user_id = ? AND request_id = ?', (session['user_id'], request_id)).fetchone()
    if exist:
        flash('You have already volunteered for this request.', 'info')
    else:
        db.execute('INSERT INTO volunteers (user_id, request_id) VALUES (?, ?)', (session['user_id'], request_id))
        db.commit()
        flash('Thank you for volunteering!', 'success')
    return redirect(url_for('request_detail', request_id=request_id))

@app.route('/messages', methods=['GET', 'POST'])
def messages():
    if not is_logged_in():
        flash('Please login to view messages.', 'danger')
        return redirect(url_for('login'))
    db = get_db()
    user_id = session['user_id']
    if request.method == 'POST':
        receiver_username = request.form['receiver']
        content = request.form['content'].strip()
        if not receiver_username or not content:
            flash('Receiver and content required.', 'danger')
            return redirect(url_for('messages'))
        receiver = db.execute('SELECT * FROM users WHERE username = ?', (receiver_username,)).fetchone()
        if not receiver:
            flash('User not found.', 'danger')
            return redirect(url_for('messages'))
        if receiver['id'] == user_id:
            flash('Cannot send message to yourself.', 'danger')
            return redirect(url_for('messages'))
        db.execute('INSERT INTO messages (sender_id, receiver_id, content) VALUES (?, ?, ?)', (user_id, receiver['id'], content))
        db.commit()
        flash('Message sent.', 'success')
        return redirect(url_for('messages'))
    contacts = db.execute('''
        SELECT u.id, u.username, MAX(m.sent_at) as last_message_at
        FROM users u
        JOIN (
            SELECT sender_id as user_id, receiver_id, sent_at FROM messages WHERE sender_id = ?
            UNION ALL
            SELECT receiver_id as user_id, sender_id, sent_at FROM messages WHERE receiver_id = ?
        ) m ON u.id = m.user_id
        WHERE u.id != ?
        GROUP BY u.id
        ORDER BY last_message_at DESC
    ''', (user_id, user_id, user_id)).fetchall()
    chat_with_id = request.args.get('user', type=int)
    chat_with_user = None
    chat_messages = []
    if chat_with_id:
        chat_with_user = db.execute('SELECT * FROM users WHERE id = ?', (chat_with_id,)).fetchone()
        if chat_with_user:
            chat_messages = db.execute('''
                SELECT m.*, su.username AS sender_username, ru.username AS receiver_username
                FROM messages m
                JOIN users su ON m.sender_id = su.id
                JOIN users ru ON m.receiver_id = ru.id
                WHERE (m.sender_id = ? AND m.receiver_id = ?)
                   OR (m.sender_id = ? AND m.receiver_id = ?)
                ORDER BY m.sent_at ASC
            ''', (user_id, chat_with_id, chat_with_id, user_id)).fetchall()
    return render_template('messages.html', contacts=contacts, chat_with_user=chat_with_user, chat_messages=chat_messages)

@app.route('/profile/<username>', methods=['GET', 'POST'])
def profile(username):
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    if user is None:
        flash('User not found.', 'danger')
        return redirect(url_for('index'))
    is_editable = is_logged_in() and session['user_id'] == user['id']
    if request.method == 'POST':
        if not is_editable:
            flash('Unauthorized.', 'danger')
            return redirect(url_for('profile', username=username))
        bio = request.form['bio'].strip()
        contact_info = request.form['contact_info'].strip()
        db.execute('UPDATE users SET bio = ?, contact_info = ? WHERE id = ?', (bio, contact_info, user['id']))
        db.commit()
        flash('Profile updated.', 'success')
        return redirect(url_for('profile', username=username))
    requests_posted = db.execute('SELECT * FROM requests WHERE user_id = ? ORDER BY created_at DESC', (user['id'],)).fetchall()
    volunteered_requests = db.execute('''
        SELECT r.*, u.username FROM volunteers v
        JOIN requests r ON v.request_id = r.id
        JOIN users u ON r.user_id = u.id
        WHERE v.user_id = ? ORDER BY r.created_at DESC
    ''', (user['id'],)).fetchall()
    return render_template('profile.html', user=user, editable=is_editable,
                           requests_posted=requests_posted, volunteered_requests=volunteered_requests)

@app.route('/admin')
def admin_dashboard():
    if not (is_logged_in() and is_admin()):
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    db = get_db()
    user_count = db.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    request_count = db.execute('SELECT COUNT(*) FROM requests').fetchone()
    message_count = db.execute('SELECT COUNT(*) FROM messages').fetchone()
    volunteer_count = db.execute('SELECT COUNT(*) FROM volunteers').fetchone()
    return render_template('admin/dashboard.html', user_count=user_count,
                           request_count=request_count, message_count=message_count,
                           volunteer_count=volunteer_count)

@app.route('/admin/users')
def admin_users():
    if not (is_logged_in() and is_admin()):
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    users = query_db('SELECT * FROM users ORDER BY id')
    return render_template('admin/users.html', users=users)

@app.route('/admin/requests')
def admin_requests():
    if not (is_logged_in() and is_admin()):
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    requests = query_db('SELECT r.*, u.username FROM requests r JOIN users u ON r.user_id = u.id ORDER BY r.created_at DESC')
    return render_template('admin/requests.html', requests=requests)

@app.route('/admin/messages')
def admin_messages():
    if not (is_logged_in() and is_admin()):
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    messages = query_db('''
        SELECT m.*, su.username AS sender_username, ru.username AS receiver_username
        FROM messages m
        JOIN users su ON m.sender_id = su.id
        JOIN users ru ON m.receiver_id = ru.id
        ORDER BY m.sent_at DESC
    ''')
    return render_template('admin/messages.html', messages=messages)

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
def admin_delete_user(user_id):
    if not (is_logged_in() and is_admin()):
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    db = get_db()
    db.execute('DELETE FROM users WHERE id = ?', (user_id,))
    db.commit()
    flash('User deleted.', 'info')
    return redirect(url_for('admin_users'))

@app.route('/admin/delete_request/<int:request_id>', methods=['POST'])
def admin_delete_request(request_id):
    if not (is_logged_in() and is_admin()):
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    db = get_db()
    db.execute('DELETE FROM requests WHERE id = ?', (request_id,))
    db.commit()
    flash('Request deleted.', 'info')
    return redirect(url_for('admin_requests'))

@app.route('/admin/delete_message/<int:message_id>', methods=['POST'])
def admin_delete_message(message_id):
    if not (is_logged_in() and is_admin()):
        flash('Admin access required.', 'danger')
        return redirect(url_for('index'))
    db = get_db()
    db.execute('DELETE FROM messages WHERE id = ?', (message_id,))
    db.commit()
    flash('Message deleted.', 'info')
    return redirect(url_for('admin_messages'))

if __name__ == '__main__':
    if not os.path.exists(DATABASE):
        init_db()
    app.run(host='0.0.0.0', port=8000, debug=True)
