"""Single-college pilot features. No automatic bank or college ERP integration."""
import csv, io
from datetime import datetime, timezone
from flask import g, request, render_template, redirect, url_for, flash, abort, Response

def install(app, connect, admin_required, record_event):
    with connect() as db:
        for table in ('notices', 'bulletins'):
            columns = {r[1] for r in db.execute(f'PRAGMA table_info({table})')}
            for name, definition in [('state', "TEXT NOT NULL DEFAULT 'ACTIVE'"), ('withdrawal_reason', "TEXT NOT NULL DEFAULT ''")]:
                if name not in columns: db.execute(f'ALTER TABLE {table} ADD COLUMN {name} {definition}')
        if 'normalization_version' not in {r[1] for r in db.execute('PRAGMA table_info(official_messages)')}:
            db.execute('ALTER TABLE official_messages ADD COLUMN normalization_version INTEGER NOT NULL DEFAULT 1')
        db.executescript('''
        CREATE TABLE IF NOT EXISTS payment_claims (utr TEXT PRIMARY KEY);
        INSERT OR IGNORE INTO payment_claims SELECT UPPER(TRIM(utr)) FROM payments;
        CREATE TABLE IF NOT EXISTS rate_limits (client TEXT, bucket TEXT, window INTEGER, hits INTEGER, PRIMARY KEY(client,bucket,window));
        CREATE TABLE IF NOT EXISTS incidents (id INTEGER PRIMARY KEY, category TEXT NOT NULL, description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'OPEN', resolution TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL);
        ''')

    @app.route('/admin/insights')
    @admin_required
    def insights():
        counts = {name:g.db.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0] for name in ('notices','bulletins','incidents')}
        counts['pending'] = g.db.execute("SELECT COUNT(*) FROM payments WHERE status='PENDING'").fetchone()[0]
        records = []
        for kind, table in [('pdf','notices'),('announcement','bulletins')]:
            records += [dict(r, kind=kind) for r in map(dict,g.db.execute(f'SELECT id,title,state,withdrawal_reason FROM {table} ORDER BY id DESC'))]
        incidents = g.db.execute('SELECT * FROM incidents ORDER BY id DESC LIMIT 100').fetchall()
        return render_template('insights.html', counts=counts, records=records, incidents=incidents)

    @app.post('/admin/withdraw/<kind>/<int:record_id>')
    @admin_required
    def withdraw(kind, record_id):
        table = {'pdf':'notices','announcement':'bulletins'}.get(kind)
        if not table: abort(404)
        reason = request.form.get('reason','').strip()
        if not 5 <= len(reason) <= 300:
            flash('Provide a withdrawal reason (5–300 characters).', 'error')
        else:
            changed = g.db.execute(f"UPDATE {table} SET state='WITHDRAWN',withdrawal_reason=? WHERE id=? AND state='ACTIVE'",(reason,record_id)).rowcount
            if changed:
                record_event('WITHDRAW_RECORD', f'{kind} #{record_id}: {reason}')
                g.db.commit()
                flash('Record withdrawn. Existing links now show the withdrawal warning.', 'success')
        return redirect(url_for('insights'))

    @app.route('/report', methods=['GET','POST'])
    def report():
        if request.method == 'POST':
            category = request.form.get('category','')
            description = request.form.get('description','').strip()
            if category not in ('Notice','Payment destination','Other') or not 10 <= len(description) <= 1500:
                flash('Choose a category and describe the issue in 10–1500 characters.', 'error')
            else:
                cursor = g.db.execute('INSERT INTO incidents (category,description,created_at) VALUES (?,?,?)',(category,description,datetime.now(timezone.utc).isoformat(timespec='seconds')))
                ticket = cursor.lastrowid
                g.db.commit()
                flash(f'Report #{ticket} submitted for college review. A report is not proof of fraud.', 'success')
                return redirect(url_for('report'))
        return render_template('report.html')

    @app.post('/admin/incidents/<int:ticket>')
    @admin_required
    def resolve_incident(ticket):
        note = request.form.get('resolution','').strip()
        if 5 <= len(note) <= 500:
            changed = g.db.execute("UPDATE incidents SET status='RESOLVED',resolution=? WHERE id=? AND status='OPEN'",(note,ticket)).rowcount
            if changed:
                record_event('RESOLVE_REPORT',f'Report #{ticket}: {note}')
                g.db.commit()
        else: flash('Enter a resolution note (5–500 characters).','error')
        return redirect(url_for('insights'))

    @app.get('/admin/audit.csv')
    @admin_required
    def export_audit():
        output = io.StringIO(newline='')
        writer = csv.writer(output)
        writer.writerow(['ID','Admin ID','Action','Detail','UTC time'])
        for row in g.db.execute('SELECT id,admin_id,action,detail,created_at FROM audit_logs ORDER BY id'):
            writer.writerow([("'"+str(v)) if str(v).lstrip().startswith(('=','+','-','@')) else v for v in row])
        return Response(output.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=nijvex-audit.csv'})
