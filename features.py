"""Student-facing trust tools; never opens or initiates payments."""
import re
from urllib.parse import urlsplit, parse_qs
from decimal import Decimal, InvalidOperation
from flask import request, render_template, g

def inspect_payment_link(raw, official):
    if not raw or len(raw) > 2048:
        raise ValueError('Paste a UPI payment link of up to 2048 characters.')
    try:
        parsed = urlsplit(raw)
        if parsed.scheme.lower() != 'upi' or parsed.netloc.lower() != 'pay' or parsed.path not in ('','/') or parsed.fragment:
            raise ValueError()
        values = parse_qs(parsed.query, keep_blank_values=True, max_num_fields=30)
    except ValueError:
        raise ValueError('Use a complete upi://pay?... link. Web links and shortened URLs are not supported.')
    if any(len(v) != 1 for v in values.values()):
        raise ValueError('This link has repeated fields. Ask the college for an unambiguous payment destination.')
    address = values.get('pa',[''])[0].strip().casefold()
    if not re.fullmatch(r'[a-z0-9._-]{2,256}@[a-z0-9._-]{2,100}', address):
        raise ValueError('The link does not contain a valid-looking pa (payment address) field.')
    amount = values.get('am',[''])[0]
    if amount:
        try:
            number=Decimal(amount)
            if not number.is_finite() or number <= 0 or number > 10000000 or number.as_tuple().exponent < -2: raise InvalidOperation()
            amount = format(number,'.2f')
        except (InvalidOperation,ValueError):
            raise ValueError('The link contains an invalid payment amount.')
    currency = values.get('cu',['INR'])[0].upper()
    if currency != 'INR': raise ValueError('Only INR payment links are supported.')
    return {'address':address,'payee':values.get('pn',['Not provided'])[0][:150],
            'amount':amount or 'Not specified','note':values.get('tn',['Not provided'])[0][:300],
            'match':address == official.strip().casefold(),
            'extra_fields': sorted(set(values)-{'pa','pn','am','cu','tn'})}

def install(app):
    @app.route('/inspect-payment',methods=['GET','POST'])
    def inspect_payment():
        result, error = None, None
        if request.method == 'POST':
            official = g.db.execute('SELECT upi FROM payment_details WHERE id=1').fetchone()['upi']
            try: result=inspect_payment_link(request.form.get('payment_link','').strip(), official)
            except ValueError as exc: error=str(exc)
        response=app.make_response(render_template('inspect_payment.html',result=result,error=error))
        response.headers['Cache-Control']='no-store'
        return response

    @app.get('/trust-guide')
    def trust_guide():
        return render_template('trust_guide.html')
