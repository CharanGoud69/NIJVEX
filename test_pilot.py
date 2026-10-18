import os, tempfile, unittest, io
_tmp = tempfile.TemporaryDirectory()
os.environ['NIJVEX_DB_PATH'] = os.path.join(_tmp.name,'test.db')
os.environ['NIJVEX_DEMO'] = '1'
from app import app, connect, normalize_message

class PilotTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.client.get('/')
    def post(self, path, data):
        self.client.get('/')
        with self.client.session_transaction() as s: token = s['csrf']
        return self.client.post(path,data=dict(data,csrf=token),follow_redirects=True)
    def login(self):
        return self.post('/admin/login',{'username':'demo_admin','password':'CampusDemo2026!'})
    def test_01_punctuation_preserved(self):
        self.assertNotEqual(normalize_message('Pay 1.00'),normalize_message('Pay 100'))
        self.assertNotEqual(normalize_message('pay a.b@bank'),normalize_message('pay a b@bank'))
    def test_02_access_and_csrf(self):
        self.assertEqual(self.client.get('/admin/insights').status_code,302)
        self.assertEqual(self.client.post('/report',data={}).status_code,400)
        self.assertEqual(self.client.get('/admin/audit.csv').status_code,302)
    def test_03_duplicate_payment(self):
        data={'name':'Test Student','roll':'TEST01','utr':'TEST123456','amount':'100.25'}
        self.assertIn(b'PENDING',self.post('/payment',data).data)
        data['utr']='test123456'
        self.assertIn(b'already been submitted',self.post('/payment',data).data)
        with connect() as db: self.assertEqual(db.execute('SELECT COUNT(*) FROM payments').fetchone()[0],1)
        self.login()
        self.post('/admin/payments/1',{'status':'VERIFIED','note':'checked'})
        with connect() as db: self.assertEqual(db.execute('SELECT status FROM payments WHERE id=1').fetchone()[0],'PENDING')
        self.post('/admin/payments/1',{'status':'VERIFIED','note':'Matched receiving bank record TEST123456 and student','bank_checked':'yes'})
        self.post('/admin/payments/1',{'status':'REJECTED','note':'overwrite attempt'})
        with connect() as db: self.assertEqual(db.execute('SELECT status FROM payments WHERE id=1').fetchone()[0],'VERIFIED')
    def test_04_withdrawal_and_api(self):
        self.login()
        self.post('/admin/bulletins',{'title':'Exam fee','category':'Fees','body':'Pay INR 100.25 before 20/10/2026.'})
        self.assertEqual(self.client.get('/notices/1/qr.png').status_code,200)
        self.post('/admin/withdraw/announcement/1',{'reason':'Replaced by corrected notice'})
        self.assertIn(b'WITHDRAWN',self.client.get('/notices/1').data)
        result=self.client.post('/api/v1/compare',json={'notice_id':1,'received':'Pay INR 100.25 before 20/10/2026.'}).get_json()
        self.assertEqual(result['registry_state'],'WITHDRAWN')
        self.assertIn(b'WITHDRAWN',self.post('/compare',{'notice_id':'1','received':'Pay INR 100.25 before 20/10/2026.'}).data)
        self.post('/admin/notices',{'title':'Original','document':(io.BytesIO(b'%PDF-1.4\nfixture'),'original.pdf')})
        self.post('/admin/withdraw/pdf/1',{'reason':'Incorrect date in original'})
        self.assertIn(b'Registered, but withdrawn',self.post('/verify',{'document':(io.BytesIO(b'%PDF-1.4\nfixture'),'received.pdf')}).data)
    def test_05_reports(self):
        self.post('/report',{'category':'Notice','description':'Suspicious fee notice shared in group'})
        self.login()
        self.assertIn(b'Suspicious fee notice',self.client.get('/admin/insights').data)
        self.post('/admin/incidents/1',{'resolution':'Compared against official notice and advised students'})
        self.assertIn(b'RESOLVED',self.client.get('/admin/insights').data)
        self.assertIn(b'RESOLVE_REPORT',self.client.get('/admin/audit.csv').data)
    def test_06_text_registry(self):
        self.login()
        self.post('/admin/messages',{'title':'Decimal notice','message':'Pay INR 1.00 only.'})
        with connect() as db:
            self.assertEqual(db.execute('SELECT normalization_version FROM official_messages ORDER BY id DESC').fetchone()[0],2)
    def test_07_pages(self):
        for path in ('/','/payment','/notices','/report','/admin/login'):
            self.assertEqual(self.client.get(path).status_code,200,path)
        self.login()
        for path in ('/admin','/admin/insights'):
            self.assertEqual(self.client.get(path).status_code,200,path)

if __name__ == '__main__': unittest.main(verbosity=2)
