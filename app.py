import os
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from database import init_db, create_user, get_user_by_username, load_chat_history
from rag_pipeline import ask_question
# from indexer import build_or_load_index
from indexer import add_document_to_index, remove_document_from_index, load_or_create_index
from config import USER_DOCUMENTS_BASE, INDEXES_BASE

app = Flask(__name__)
app.secret_key = "super-secret-saaS-key-2026-change-in-production"
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50 MB max upload


def get_user_folder(user_id):
    return os.path.join(USER_DOCUMENTS_BASE, str(user_id))


def get_index_paths(user_id):
    uid = str(user_id)
    return {
        'index': os.path.join(INDEXES_BASE, f"{uid}_vector.index"),
        'chunks': os.path.join(INDEXES_BASE, f"{uid}_chunks.npy"),
        'metadata': os.path.join(INDEXES_BASE, f"{uid}_metadata.npy"),
    }


# ────────────────────────────────────────────────
# One-time initialization (runs when app.py is imported)
# ────────────────────────────────────────────────
init_db()
os.makedirs(USER_DOCUMENTS_BASE, exist_ok=True)
os.makedirs(INDEXES_BASE, exist_ok=True)



@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('chat'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user_id = create_user(username, password)
        if user_id:
            flash('✅ Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        else:
            flash('❌ Username already exists.', 'error')
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user_data = get_user_by_username(username)
        if user_data and check_password_hash(user_data[1], password):  # check_password_hash imported below
            session['user_id'] = user_data[0]
            flash('✅ Welcome back!', 'success')
            return redirect(url_for('chat'))
        else:
            flash('❌ Invalid username or password.', 'error')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('👋 Logged out successfully.', 'success')
    return redirect(url_for('login'))


@app.route('/chat')
def chat():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('chat.html')


@app.route('/history')
def get_history():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    rows = load_chat_history(session['user_id'])
    history = []
    for q, a in rows:
        history.append({'role': 'user', 'content': q})
        history.append({'role': 'assistant', 'content': a})
    return jsonify(history)


@app.route('/files')
def get_files():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    user_folder = get_user_folder(session['user_id'])
    if not os.path.exists(user_folder):
        return jsonify([])
    files = [f for f in os.listdir(user_folder) if os.path.isfile(os.path.join(user_folder, f))]
    return jsonify(files)


# app.py ─ upload route
@app.route('/upload', methods=['POST'])
def upload_file():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    user_id = session['user_id']
    user_folder = get_user_folder(user_id)

    # ✅ CREATE USER FOLDER IF NOT EXISTS
    os.makedirs(user_folder, exist_ok=True)

    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    filepath = os.path.join(user_folder, file.filename)
    file.save(filepath)

    success, message = add_document_to_index(user_id, filepath)

    if success:
        return jsonify({'success': True, 'message': message})
    else:
        if os.path.exists(filepath):
            os.remove(filepath)
        return jsonify({'error': message}), 400

# app.py ─ delete route
@app.route('/delete/<filename>', methods=['DELETE'])
def delete_file(filename):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    user_id = session['user_id']
    user_folder = get_user_folder(user_id)
    filepath = os.path.join(user_folder, filename)

    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404

    # First remove from index
    success, msg = remove_document_from_index(user_id, filename)

    if not success:
        return jsonify({'error': msg}), 500

    # Then remove physical file
    os.remove(filepath)

    return jsonify({'success': True, 'message': msg})

@app.route('/ask', methods=['POST'])
def ask():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    user_id = str(session['user_id'])
    data = request.get_json()
    question = data.get('question', '').strip()

    if not question:
        return jsonify({'error': 'Empty question'}), 400

    try:
        answer, source = ask_question(question, user_id)
        return jsonify({'answer': answer, 'source': source})
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500


from werkzeug.security import check_password_hash  # needed for login

if __name__ == '__main__':
    init_db()
    app.run(debug=True)