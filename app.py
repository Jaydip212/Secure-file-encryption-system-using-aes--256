import os
import sqlite3
import bcrypt
import mimetypes
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session, g, send_file
from werkzeug.utils import secure_filename
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from Crypto.Random import get_random_bytes

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key-change-in-production'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ENCRYPTED_FOLDER'] = 'encrypted'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10 MB limit
DATABASE = 'database.db'

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['ENCRYPTED_FOLDER'], exist_ok=True)

class User(UserMixin):
    def __init__(self, id, username, email):
        self.id = id
        self.username = username
        self.email = email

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
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                original_filename TEXT NOT NULL,
                encrypted_filename TEXT NOT NULL,
                encryption_key BLOB NOT NULL,
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES Users (id)
            )
        ''')
        db.commit()

@login_manager.user_loader
def load_user(user_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM Users WHERE id = ?', (user_id,))
    user_data = cursor.fetchone()
    if user_data:
        return User(id=user_data['id'], username=user_data['username'], email=user_data['email'])
    return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return redirect(url_for('register'))

        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute('INSERT INTO Users (username, email, password_hash) VALUES (?, ?, ?)', (username, email, password_hash))
            db.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username or email already exists.', 'danger')
            return redirect(url_for('register'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        db = get_db()
        cursor = db.cursor()
        cursor.execute('SELECT * FROM Users WHERE username = ?', (username,))
        user_data = cursor.fetchone()
        
        if user_data and bcrypt.checkpw(password.encode('utf-8'), user_data['password_hash'].encode('utf-8')):
            user = User(id=user_data['id'], username=user_data['username'], email=user_data['email'])
            login_user(user)
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM Files WHERE user_id = ? ORDER BY upload_date DESC', (current_user.id,))
    files = cursor.fetchall()
    return render_template('dashboard.html', files=files)

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(request.url)
        if file:
            filename = secure_filename(file.filename)
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(temp_path)
            
            # Encrypt logic here directly (merging upload/encrypt for simplicity, or we can use another endpoint)
            return encrypt_file(temp_path, filename)
            
    return render_template('upload.html')

@app.route('/encrypt', methods=['POST'])
@login_required
def encrypt():
    # Helper endpoint if JS calls it directly (optional, doing it in upload for conventional forms)
    pass

def encrypt_file(filepath, original_filename):
    with open(filepath, 'rb') as f:
        data = f.read()

    key = get_random_bytes(32) # AES-256 requires 32-byte key
    iv = get_random_bytes(16)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    
    # Pad the data
    encrypted_data = cipher.encrypt(pad(data, AES.block_size))
    
    # Prepend IV to the encrypted data for storage
    encrypted_file_content = iv + encrypted_data
    
    encrypted_filename = f"enc_{original_filename}_{get_random_bytes(4).hex()}.bin"
    encrypted_file_path = os.path.join(app.config['ENCRYPTED_FOLDER'], encrypted_filename)
    
    with open(encrypted_file_path, 'wb') as f:
        f.write(encrypted_file_content)

    # Clean up temp file
    os.remove(filepath)

    # Save to db
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        'INSERT INTO Files (user_id, original_filename, encrypted_filename, encryption_key) VALUES (?, ?, ?, ?)',
        (current_user.id, original_filename, encrypted_filename, key)
    )
    db.commit()

    flash(f"File '{original_filename}' successfully uploaded and encrypted.", "success")
    return redirect(url_for('dashboard'))

@app.route('/decrypt/<int:file_id>', methods=['GET', 'POST'])
@login_required
def decrypt(file_id):
    # This page just confirms decryption, or can be hit via POST
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM Files WHERE id = ? AND user_id = ?', (file_id, current_user.id))
    file_record = cursor.fetchone()
    
    if not file_record:
        flash("File not found or access denied.", "danger")
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        return redirect(url_for('download', file_id=file_id))

    return render_template('decrypt.html', file=file_record)

@app.route('/download/<int:file_id>')
@login_required
def download(file_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM Files WHERE id = ? AND user_id = ?', (file_id, current_user.id))
    file_record = cursor.fetchone()

    if not file_record:
        flash("File not found or access denied.", "danger")
        return redirect(url_for('dashboard'))

    encrypted_filepath = os.path.join(app.config['ENCRYPTED_FOLDER'], file_record['encrypted_filename'])
    if not os.path.exists(encrypted_filepath):
        flash("Encrypted file missing from server.", "danger")
        return redirect(url_for('dashboard'))

    with open(encrypted_filepath, 'rb') as f:
        encrypted_content = f.read()

    # Extract IV
    iv = encrypted_content[:16]
    encrypted_data = encrypted_content[16:]
    key = file_record['encryption_key']

    try:
        cipher = AES.new(key, AES.MODE_CBC, iv)
        decrypted_data = unpad(cipher.decrypt(encrypted_data), AES.block_size)
    except Exception as e:
        flash(f"Decryption failed. Error: {str(e)}", "danger")
        return redirect(url_for('dashboard'))

    decrypted_temp_path = os.path.join(app.config['UPLOAD_FOLDER'], "dec_" + file_record['original_filename'])
    with open(decrypted_temp_path, 'wb') as f:
        f.write(decrypted_data)

    mime_type, _ = mimetypes.guess_type(file_record['original_filename'])
    if not mime_type:
        mime_type = 'application/octet-stream'

    return send_file(decrypted_temp_path, as_attachment=True, download_name=file_record['original_filename'], mimetype=mime_type)

if __name__ == '__main__':
    # Initialize DB before running
    init_db()
    app.run(debug=True, port=5000)
