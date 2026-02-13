from flask import Blueprint, render_template, request, redirect, url_for, current_app, session
from werkzeug.utils import secure_filename
import os
import json
import uuid
import html

bp = Blueprint('main', __name__)


UPLOAD_SUBDIR = 'uploads'
ALLOWED_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.mp4', '.webm', '.ogg'}

# admin password (set ADMIN_PASS in environment for production)
ADMIN_PASS = os.environ.get('ADMIN_PASS', '1234')


def upload_folder_path():
    return os.path.join(os.path.dirname(__file__), 'static', UPLOAD_SUBDIR)


def items_file_path():
    return os.path.join(upload_folder_path(), 'items.json')


def ensure_storage():
    folder = upload_folder_path()
    os.makedirs(folder, exist_ok=True)
    items_file = items_file_path()
    if not os.path.exists(items_file):
        with open(items_file, 'w', encoding='utf-8') as f:
            json.dump([], f)


def load_items():
    ensure_storage()
    with open(items_file_path(), 'r', encoding='utf-8') as f:
        return json.load(f)


def save_items(items):
    ensure_storage()
    with open(items_file_path(), 'w', encoding='utf-8') as f:
        json.dump(items, f, indent=2)


def allowed_file(filename):
    _, ext = os.path.splitext(filename.lower())
    return ext in ALLOWED_EXT


def is_admin():
    return bool(session.get('is_admin'))


def is_customer():
    return bool(session.get('is_customer'))


def messages_file_path():
    return os.path.join(upload_folder_path(), 'messages.json')


def load_messages():
    ensure_storage()
    mf = messages_file_path()
    if not os.path.exists(mf):
        with open(mf, 'w', encoding='utf-8') as f:
            json.dump([], f)
    with open(mf, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_messages(messages):
    ensure_storage()
    with open(messages_file_path(), 'w', encoding='utf-8') as f:
        json.dump(messages, f, indent=2)


@bp.route('/')
def index():
    return render_template('index.html')


@bp.route('/products', methods=['GET', 'POST'])
def products():
    items = load_items()
    return render_template('product.html', items=items)


@bp.route('/admin/login', methods=['POST'])
def admin_login():
    pw = request.form.get('password', '')
    if pw == ADMIN_PASS:
        session['is_admin'] = True
    return redirect(url_for('main.admin_dashboard'))


@bp.route('/admin/logout')
def admin_logout():
    session.pop('is_admin', None)
    return redirect(url_for('main.index'))


@bp.route('/customer/login', methods=['POST'])
def customer_login():
    email = request.form.get('email', '').strip()
    if email:
        session['is_customer'] = True
        session['customer_email'] = html.escape(email)
    return redirect(url_for('main.customer_dashboard'))


@bp.route('/customer/logout')
def customer_logout():
    session.pop('is_customer', None)
    session.pop('customer_email', None)
    return redirect(url_for('main.index'))


@bp.route('/customer/dashboard', methods=['GET', 'POST'])
def customer_dashboard():
    if not is_customer():
        return redirect(url_for('main.index'))
    
    # Handle uploads
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        file = request.files.get('file')

        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            unique = f"{uuid.uuid4().hex}_{filename}"
            dest_folder = upload_folder_path()
            os.makedirs(dest_folder, exist_ok=True)
            dest_path = os.path.join(dest_folder, unique)
            file.save(dest_path)

            item = {
                'filename': f"{UPLOAD_SUBDIR}/{unique}",
                'title': html.escape(title or filename),
                'price': '0',
                'uploaded_by': 'customer'
            }

            items = load_items()
            items.insert(0, item)
            save_items(items)

        return redirect(url_for('main.customer_dashboard'))
    
    items = load_items()
    # Customers only see admin-uploaded items
    items = [it for it in items if it.get('uploaded_by', 'admin') == 'admin']
    return render_template('customer_dashboard.html', items=items)


@bp.route('/admin/dashboard', methods=['GET', 'POST'])
def admin_dashboard():
    if not is_admin():
        return redirect(url_for('main.index'))
    
    # Handle uploads
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        price = request.form.get('price', '').strip()
        file = request.files.get('file')

        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            unique = f"{uuid.uuid4().hex}_{filename}"
            dest_folder = upload_folder_path()
            os.makedirs(dest_folder, exist_ok=True)
            dest_path = os.path.join(dest_folder, unique)
            file.save(dest_path)

            item = {
                'filename': f"{UPLOAD_SUBDIR}/{unique}",
                'title': html.escape(title or filename),
                'price': html.escape(price or ''),
                'uploaded_by': 'admin'
            }

            items = load_items()
            items.insert(0, item)
            save_items(items)

        return redirect(url_for('main.admin_dashboard'))
    
    items = load_items()
    return render_template('admin_dashboard.html', items=items)


@bp.route('/admin/delete', methods=['POST'])
def admin_delete():
    if not is_admin():
        return redirect(url_for('main.index'))

    filename = request.form.get('filename')
    if not filename:
        return redirect(url_for('main.admin_dashboard'))

    # ensure safe path and that it's inside our uploads folder
    if filename.startswith(UPLOAD_SUBDIR + '/') and '..' not in filename:
        rel = filename[len(UPLOAD_SUBDIR) + 1:]
        full_path = os.path.join(upload_folder_path(), rel)
        try:
            if os.path.exists(full_path):
                os.remove(full_path)
        except Exception:
            pass

        # remove from items list
        items = load_items()
        items = [it for it in items if it.get('filename') != filename]
        save_items(items)

    return redirect(url_for('main.admin_dashboard'))


@bp.route('/support', methods=['GET', 'POST'])
def support():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()

        if name and email and subject and message:
            msg_item = {
                'name': html.escape(name),
                'email': html.escape(email),
                'subject': html.escape(subject),
                'message': html.escape(message),
                'timestamp': str(uuid.uuid4())
            }
            messages = load_messages()
            messages.insert(0, msg_item)
            save_messages(messages)
        
        return redirect(url_for('main.support'))
    
    return render_template('support.html')


@bp.route('/admin/support')
def admin_support():
    if not is_admin():
        return redirect(url_for('main.index'))
    
    messages = load_messages()
    return render_template('admin_support.html', messages=messages)


@bp.route('/admin/support/delete', methods=['POST'])
def admin_support_delete():
    if not is_admin():
        return redirect(url_for('main.index'))
    
    msg_id = request.form.get('message_id')
    if msg_id:
        messages = load_messages()
        messages = [m for m in messages if m.get('timestamp') != msg_id]
        save_messages(messages)
    
    return redirect(url_for('main.admin_support'))
