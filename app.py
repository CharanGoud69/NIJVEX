import secrets, time
import os, sqlite3, hashlib, hmac, re, unicodedata, difflib, io
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, g, jsonify, send_file, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from decimal import Decimal, InvalidOperation

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get('NIJVEX_DB_PATH', os.environ.get('EDUSHIELD_DB_PATH', os.path.join(BASE, 'campusproof.db')))
DEMO = os.environ.get('NIJVEX_DEMO', '0') == '1'
if not DEMO and (len(os.environ.get('SECRET_KEY', '')) < 32 or len(os.environ.get('DEMO_ADMIN_PASSWORD', '')) < 12):
    raise RuntimeError('Set SECRET_KEY (32+ characters) and DEMO_ADMIN_PASSWORD (12+ characters), or use NIJVEX_DEMO=1 for a local demonstration.')
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'local-demo-only-change-before-deployment')
app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
# HTTPS-only cookies on public HTTPS deployments; local HTTP demo remains usable.
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('HTTPS_ONLY', '0') == '1'

def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA busy_timeout=5000')
    return db

@app.before_request
def before():
    g.db = connect()
    if request.method == 'POST':
        bucket = request.path if request.path in ('/admin/login', '/payment', '/check-payment', '/report') else 'other'
        limit = 10 if bucket == '/admin/login' else 60
        key = hashlib.sha256((request.remote_addr or 'unknown').encode()).hexdigest()
        window = int(time.time()) // 600
        g.db.execute('DELETE FROM rate_limits WHERE window < ?', (window,))
        g.db.execute('INSERT INTO rate_limits (client,bucket,window,hits) VALUES (?,?,?,1) ON CONFLICT(client,bucket,window) DO UPDATE SET hits=hits+1', (key,bucket,window))
        hits = g.db.execute('SELECT hits FROM rate_limits WHERE client=? AND bucket=? AND window=?', (key,bucket,window)).fetchone()[0]
        g.db.commit()
        if hits > limit: return ('Too many attempts. Try again in 10 minutes.', 429)
    if request.method == 'POST' and request.path != '/api/v1/compare':
        expected = session.get('csrf')
        submitted = request.form.get('csrf', '')
        if not expected or not hmac.compare_digest(expected, submitted):
            return ('Invalid form token. Refresh the page and try again.', 400)

@app.after_request
def security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    # Back-button pages must never disclose old admin or payment details after logout.
    if request.path.startswith('/admin') or request.path in ('/check-payment', '/payment'):
        response.headers['Cache-Control'] = 'no-store, private'
    return response

@app.teardown_request
def teardown(exc):
    db = g.pop('db', None)
    if db is not None: db.close()

@app.context_processor
def ctx():
    import secrets
    if 'csrf' not in session: session['csrf'] = secrets.token_hex(24)
    return {'csrf': session['csrf'], 'is_admin': session.get('admin_id') is not None, 'demo_mode': DEMO}

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get('admin_id'):
            flash('Please log in as an authorized college admin.', 'warning')
            return redirect(url_for('login'))
        return fn(*args, **kwargs)
    return wrapper

def pdf_contents(field):
    f = request.files.get(field)
    if not f or not f.filename: raise ValueError('Choose a PDF file.')
    if not f.filename.lower().endswith('.pdf'): raise ValueError('Only PDF files are supported.')
    content = f.read(8 * 1024 * 1024 + 1)
    if len(content) > 8 * 1024 * 1024: raise ValueError('PDF must be under 8 MB.')
    if not content.startswith(b'%PDF-'): raise ValueError('This file does not appear to be a PDF.')
    return f, content

@app.route('/')
def home():
    bulletins = g.db.execute('SELECT id,title,category,published_at FROM bulletins ORDER BY id DESC LIMIT 5').fetchall()
    notices = g.db.execute('SELECT id,title,created_at FROM notices ORDER BY id DESC LIMIT 5').fetchall()
    details = g.db.execute('SELECT * FROM payment_details WHERE id=1').fetchone()
    return render_template('home.html', notices=notices, details=details, bulletins=bulletins)

@app.route('/verify', methods=['POST'])
def verify():
    try: f, data = pdf_contents('document')
    except ValueError as exc:
        flash(str(exc), 'error'); return redirect(url_for('home'))
    digest = hashlib.sha256(data).hexdigest()
    match = g.db.execute('SELECT title,created_at,state FROM notices WHERE sha256=?', (digest,)).fetchone()
    return render_template('result.html', match=match, digest=digest)


def normalize_upi(value):
    return value.strip().casefold()

@app.route('/verify-upi', methods=['POST'])
def verify_upi():
    entered = normalize_upi(request.form.get('upi', ''))
    if not re.fullmatch(r'[a-z0-9._-]{2,256}@[a-z0-9._-]{2,100}', entered):
        flash('Enter a valid-looking UPI ID (example: fees@bank).', 'error')
        return redirect(url_for('home') + '#upi-verification')
    details = g.db.execute('SELECT payee, upi FROM payment_details WHERE id=1').fetchone()
    official = normalize_upi(details['upi']) if details else ''
    match = bool(official) and hmac.compare_digest(entered, official)
    return render_template('upi_result.html', match=match, entered=entered,
                           payee=details['payee'] if details else None)

@app.route('/payment', methods=['GET', 'POST'])
def payment():
    if request.method == 'POST':
        name = request.form.get('name','').strip()[:100]
        roll = request.form.get('roll','').strip()[:40]
        utr = request.form.get('utr','').strip().upper()[:80]
        amount = request.form.get('amount','').strip()
        if not all([name,roll,utr,amount]): flash('Fill in all fields.', 'error')
        else:
            try:
                amount_decimal = Decimal(amount)
                if not amount_decimal.is_finite() or amount_decimal <= 0 or amount_decimal.as_tuple().exponent < -2:
                    raise ValueError()
                amount_paise = int(amount_decimal * 100)
                if not (1 <= amount_paise <= 1000000000): raise ValueError()
                if not re.fullmatch(r'[A-Z0-9-]{6,80}', utr):
                    raise ValueError()
                g.db.execute('INSERT INTO payment_claims (utr) VALUES (?)', (utr,))
                g.db.execute('INSERT INTO payments (name,roll,utr,amount_paise,status,created_at) VALUES (?,?,?,?,?,?)', (name,roll,utr,amount_paise,'PENDING',datetime.now(timezone.utc).isoformat(timespec='seconds')))
                g.db.commit()
                flash('Request submitted. PENDING until an authorized college official checks the bank records.', 'success')
                return redirect(url_for('payment'))
            except sqlite3.IntegrityError:
                g.db.rollback()
                flash('This payment reference has already been submitted. Contact the college office if you need help.', 'error')
            except (ValueError, OverflowError, InvalidOperation): flash('Enter a valid amount (up to two decimals) and a reference of 6–80 letters, digits or hyphens.', 'error')
    details = g.db.execute('SELECT * FROM payment_details WHERE id=1').fetchone()
    return render_template('payment.html', details=details)

@app.route('/check-payment', methods=['POST'])
def check_payment():
    roll = request.form.get('roll','').strip()
    utr = request.form.get('utr','').strip().upper()
    row = g.db.execute('SELECT status,amount_paise,review_note,reviewed_at FROM payments WHERE roll=? AND utr=? ORDER BY id DESC LIMIT 1',(roll,utr)).fetchone()
    return render_template('payment_status.html', result=row)

@app.route('/admin/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username','')
        password = request.form.get('password','')
        row = g.db.execute('SELECT * FROM admins WHERE username=?',(username,)).fetchone()
        if row and check_password_hash(row['password_hash'],password):
            session.clear()
            session['admin_id'] = row['id']
            flash('Logged in.', 'success')
            return redirect(url_for('admin'))
        flash('Invalid credentials.', 'error')
    return render_template('login.html')

@app.route('/admin/logout', methods=['POST'])
@admin_required
def logout():
    session.clear(); flash('Logged out.', 'success')
    return redirect(url_for('home'))

@app.route('/admin')
@admin_required
def admin():
    notices = g.db.execute('SELECT * FROM notices ORDER BY id DESC').fetchall()
    payments = g.db.execute('SELECT * FROM payments ORDER BY id DESC').fetchall()
    bulletins = g.db.execute('SELECT * FROM bulletins ORDER BY id DESC').fetchall()
    audit_logs = g.db.execute('SELECT action,detail,created_at FROM audit_logs ORDER BY id DESC LIMIT 15').fetchall()
    details = g.db.execute('SELECT * FROM payment_details WHERE id=1').fetchone()
    messages = g.db.execute('SELECT title, created_at FROM official_messages ORDER BY id DESC').fetchall()
    return render_template('admin.html', notices=notices, payments=payments, details=details, messages=messages, bulletins=bulletins, audit_logs=audit_logs)

@app.route('/admin/notices', methods=['POST'])
@admin_required
def add_notice():
    title = request.form.get('title','').strip()[:150]
    if not title: flash('Enter a notice title.', 'error'); return redirect(url_for('admin'))
    try: f, data = pdf_contents('document')
    except ValueError as exc: flash(str(exc), 'error'); return redirect(url_for('admin'))
    digest = hashlib.sha256(data).hexdigest()
    try:
        g.db.execute('INSERT INTO notices (title,filename,sha256,created_at) VALUES (?,?,?,?)',(title, secure_filename(f.filename), digest, datetime.now(timezone.utc).isoformat(timespec='seconds')))
        record_event('REGISTER_PDF', title)
        g.db.commit(); flash('Official document fingerprint registered. PDF content is not stored.', 'success')
    except sqlite3.IntegrityError: flash('This exact PDF is already registered.', 'warning')
    return redirect(url_for('admin'))

@app.route('/admin/payment-details', methods=['POST'])
@admin_required
def update_details():
    payee = request.form.get('payee','').strip()[:120]
    upi = request.form.get('upi','').strip()[:120]
    if not payee or not re.fullmatch(r'[a-z0-9._-]{2,256}@[a-z0-9._-]{2,100}', normalize_upi(upi)):
        flash('Payee and a valid-looking UPI ID are required.', 'error')
    else:
        g.db.execute('UPDATE payment_details SET payee=?,upi=? WHERE id=1',(payee,normalize_upi(upi)))
        record_event('UPDATE_UPI', 'Changed official demo payment destination')
        g.db.commit(); flash('Official payment instructions updated.', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/payments/<int:payment_id>', methods=['POST'])
@admin_required
def review_payment(payment_id):
    payment_row = g.db.execute('SELECT * FROM payments WHERE id=?', (payment_id,)).fetchone()
    if payment_row is None: abort(404)
    if payment_row['status'] != 'PENDING':
        flash('This request was already reviewed. Final decisions cannot be overwritten.', 'error')
        return redirect(url_for('admin'))
    status = request.form.get('status','')
    note = request.form.get('note','').strip()[:500]
    bank_checked = request.form.get('bank_checked') == 'yes'
    if not note:
        flash('A review note is required for accountability.', 'error')
    elif status not in ('VERIFIED','REJECTED'):
        flash('Invalid status.', 'error')
    elif status == 'VERIFIED' and not bank_checked:
        flash('To verify a payment, confirm that actual college bank/UPI receiving records were checked.', 'error')
    else:
        updated = g.db.execute("UPDATE payments SET status=?,review_note=?,reviewed_at=? WHERE id=? AND status='PENDING'",(status,note,datetime.now(timezone.utc).isoformat(timespec='seconds'),payment_id)).rowcount
        if not updated:
            g.db.rollback()
            flash('Another administrator already reviewed this request.', 'warning')
            return redirect(url_for('admin'))
        record_event('PAYMENT_REVIEW', f'Request #{payment_id}: {status}')
        g.db.commit(); flash('Payment request updated.', 'success')
    return redirect(url_for('admin'))


def normalize_message(value):
    # Casefold, normalize spacing and punctuation but preserve meaningful numbers.
    value = unicodedata.normalize('NFKC', value).casefold()
    return ' '.join(value.split())  # Preserve punctuation, decimal points and payment identifiers.

@app.route('/verify-text', methods=['POST'])
def verify_text():
    message = request.form.get('message', '').strip()
    if not message or len(message) > 3000:
        flash('Enter a message of 1 to 3000 characters.', 'error')
        return redirect(url_for('home'))
    normalized = normalize_message(message)
    if not normalized:
        flash('Enter a message containing words or numbers.', 'error')
        return redirect(url_for('home'))
    # Optional smarter comparison: user explicitly selects an admin-published notice.
    selected_id = request.form.get('notice_id', '').strip()
    if selected_id:
        try: bulletin = get_bulletin(int(selected_id))
        except (ValueError,TypeError):
            flash('Choose a valid published notice.', 'error')
            return redirect(url_for('home'))
        comparison = compare_texts(bulletin['body'], message)
        result = app.make_response(render_template('compare_result.html', bulletin=bulletin,
                                                   received=message, comparison=comparison))
        result.headers['Cache-Control'] = 'no-store'
        return result
    digest = hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    exact = g.db.execute('SELECT title, created_at FROM official_messages WHERE message_hash=? AND normalization_version=2', (digest,)).fetchone()
    # No probabilistic decision is treated as verification.
    return render_template('text_result.html', match=exact)

@app.route('/admin/messages', methods=['POST'])
@admin_required
def register_message():
    title = request.form.get('title', '').strip()[:150]
    message = request.form.get('message', '').strip()
    if not title or not message or len(message) > 3000:
        flash('Enter a title and message (max 3000 characters).', 'error')
        return redirect(url_for('admin'))
    normalized = normalize_message(message)
    if not normalized:
        flash('Official message needs some text.', 'error')
        return redirect(url_for('admin'))
    digest = hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    try:
        g.db.execute('INSERT INTO official_messages (title, message_hash, created_at, normalization_version) VALUES (?, ?, ?, 2)',
                     (title, digest, datetime.now(timezone.utc).isoformat(timespec='seconds')))
        record_event('REGISTER_TEXT', title)
        g.db.commit()
        flash('Official text fingerprint registered. Message content was not stored.', 'success')
    except sqlite3.IntegrityError:
        flash('This exact normalized message is already registered.', 'warning')
    return redirect(url_for('admin'))

def record_event(action, detail):
    # Called only inside admin-protected routes; commit with the corresponding update.
    g.db.execute('INSERT INTO audit_logs (admin_id, action, detail, created_at) VALUES (?,?,?,?)',
                 (session.get('admin_id'), action, detail[:180], datetime.now(timezone.utc).isoformat(timespec='seconds')))


def get_bulletin(notice_id):
    row = g.db.execute('SELECT id,title,category,body,published_at,state,withdrawal_reason FROM bulletins WHERE id=?', (notice_id,)).fetchone()
    if row is None: abort(404)
    return row


def extracted_details(message):
    # Advisory hints only; wording and date-format variations may be missed.
    amount_pattern = r'(?i)(?:₹|\brs\.?\s*|\binr\s*)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)'
    amounts = []
    for a in re.findall(amount_pattern, message):
        try: amounts.append(str(Decimal(a.replace(',', '')).normalize()))
        except InvalidOperation: pass
    upis = re.findall(r'(?i)\b[a-z0-9._-]{2,256}@[a-z0-9._-]{2,100}\b', message)
    dates = re.findall(r'(?i)\b\d{1,2}(?:[-/.]\d{1,2}[-/.]\d{2,4}|\s+(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{4})\b', message)
    return {'amounts': sorted(set(amounts)), 'upi_ids': sorted(set(u.casefold() for u in upis)),
            'dates': sorted(set(d.casefold() for d in dates))}


def compare_texts(official, received):
    left, right = normalize_message(official), normalize_message(received)
    exact = bool(left) and left == right
    a, b = extracted_details(official), extracted_details(received)
    fields = [{'field': label, 'official': ', '.join(a[key]) or 'Not specified',
               'received': ', '.join(b[key]) or 'Not specified', 'different': a[key] != b[key]}
              for key,label in [('amounts','Amount'), ('dates','Date/deadline'), ('upi_ids','UPI ID')]
              if a[key] or b[key]]
    original_words, submitted_words = left.split(), right.split()
    changed_parts = []
    for op,i,j,k,l in difflib.SequenceMatcher(None,original_words,submitted_words,autojunk=False).get_opcodes():
        if op != 'equal':
            changed_parts.append({'expected': ' '.join(original_words[i:j]) or '—',
                                  'received': ' '.join(submitted_words[k:l]) or '—'})
        if len(changed_parts) >= 8: break
    return {'status': 'MATCH' if exact else 'DIFFERENT', 'exact_match': exact,
            'fields': fields, 'word_changes': changed_parts,
            'explanation': ('Normalized text matches this specific admin-published notice.' if exact
                            else 'This text differs from the selected admin-published notice. A difference does not prove fraud.')}


@app.route('/notices')
def notice_board():
    bulletins = g.db.execute('SELECT id,title,category,body,published_at,state,withdrawal_reason FROM bulletins ORDER BY id DESC').fetchall()
    return render_template('notice_board.html', bulletins=bulletins)


@app.route('/notices/<int:notice_id>')
def notice_detail(notice_id):
    bulletin = get_bulletin(notice_id)
    return render_template('notice_detail.html', bulletin=bulletin)


@app.route('/notices/<int:notice_id>/qr.png')
def notice_qr(notice_id):
    get_bulletin(notice_id)
    import qrcode
    link = url_for('notice_detail', notice_id=notice_id, _external=True)
    img = qrcode.make(link)
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    response = send_file(buffer, mimetype='image/png', download_name=f'nijvex-notice-{notice_id}.png')
    response.headers['Cache-Control'] = 'no-store'
    return response


@app.route('/compare', methods=['POST'])
def compare_notice():
    try: notice_id = int(request.form.get('notice_id', ''))
    except (ValueError, TypeError):
        flash('Choose an official announcement first.', 'error')
        return redirect(url_for('notice_board'))
    bulletin = get_bulletin(notice_id)
    received = request.form.get('received', '').strip()
    if not received or len(received) > 3000:
        flash('Paste a received message (maximum 3000 characters).', 'error')
        return redirect(url_for('notice_detail',notice_id=notice_id))
    comparison = compare_texts(bulletin['body'], received)
    comparison['registry_state'] = bulletin['state']
    response = app.make_response(render_template('compare_result.html', bulletin=bulletin, received=received, comparison=comparison))
    response.headers['Cache-Control'] = 'no-store'
    return response


@app.route('/api/v1/notices', methods=['GET'])
def public_notice_api():
    rows = g.db.execute('SELECT id,title,category,published_at,state,withdrawal_reason FROM bulletins ORDER BY id DESC LIMIT 100').fetchall()
    return jsonify({'notices': [dict(r) for r in rows], 'source': 'NIJVEX registry', 'demo': DEMO})


@app.route('/api/v1/compare', methods=['POST'])
def public_compare_api():
    if not request.is_json:
        return jsonify({'error': 'Send JSON with notice_id (integer) and received (text).'}), 415
    obj = request.get_json(silent=True)
    if not isinstance(obj, dict): return jsonify({'error':'Invalid JSON body.'}),400
    notice_id, received = obj.get('notice_id'), obj.get('received')
    if type(notice_id) is not int or notice_id <= 0 or not isinstance(received,str) or not (1 <= len(received.strip()) <= 3000):
        return jsonify({'error':'Valid notice_id and received text (1–3000 characters) required.'}),400
    row = g.db.execute('SELECT title,body,state FROM bulletins WHERE id=?', (notice_id,)).fetchone()
    if row is None: return jsonify({'error':'Notice not found.'}),404
    return jsonify({'notice_id': notice_id, 'notice_title': row['title'], 'registry_state': row['state'], 'comparison': compare_texts(row['body'], received.strip()),
                    'warning': 'A mismatch does not automatically mean fraud; a match is limited to the NIJVEX registry.'})


@app.route('/admin/bulletins', methods=['POST'])
@admin_required
def add_bulletin():
    title = request.form.get('title','').strip()
    category = request.form.get('category','').strip()
    body = request.form.get('body','').strip()
    if not (1 <= len(title) <= 150) or category not in ('General', 'Examination', 'Fees', 'Scholarship', 'Other') or not (1 <= len(body) <= 3000):
        flash('Enter a title, category, and public official text (max 3000 characters).','error')
        return redirect(url_for('admin'))
    g.db.execute('INSERT INTO bulletins (title,category,body,published_at) VALUES (?,?,?,?)',
                 (title,category,body,datetime.now(timezone.utc).isoformat(timespec='seconds')))
    record_event('PUBLISH_NOTICE', title)
    g.db.commit()
    flash('Official notice published to the student notice board.','success')
    return redirect(url_for('admin'))


def init_db():
    with connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS bulletins (id INTEGER PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL, body TEXT NOT NULL, published_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, admin_id INTEGER, action TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS official_messages (id INTEGER PRIMARY KEY, title TEXT NOT NULL, message_hash TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS admins (id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS notices (id INTEGER PRIMARY KEY, title TEXT NOT NULL, filename TEXT NOT NULL, sha256 TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS payment_details (id INTEGER PRIMARY KEY, payee TEXT NOT NULL, upi TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, name TEXT NOT NULL, roll TEXT NOT NULL, utr TEXT NOT NULL, amount_paise INTEGER NOT NULL, status TEXT NOT NULL, review_note TEXT DEFAULT '', created_at TEXT NOT NULL, reviewed_at TEXT);
        ''')
        db.execute("INSERT OR IGNORE INTO payment_details (id,payee,upi) VALUES (1,'DEMO COLLEGE ACCOUNT — NOT FOR REAL PAYMENTS','demo-college@example')")
        user = os.environ.get('DEMO_ADMIN_USER','demo_admin')
        password = os.environ.get('DEMO_ADMIN_PASSWORD','CampusDemo2026!')
        db.execute('INSERT OR IGNORE INTO admins (username,password_hash) VALUES (?,?)',(user,generate_password_hash(password)))
        db.commit()

init_db()
from pilot import install
install(app, connect, admin_required, record_event)
from features import install as install_features
install_features(app)
if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
