import unittest
from test_pilot import app
from features import inspect_payment_link

class TrustToolTests(unittest.TestCase):
    def test_valid_destination(self):
        r=inspect_payment_link('upi://pay?pa=DEMO-COLLEGE%40example&pn=Untrusted+Name&am=1500&cu=INR','demo-college@example')
        self.assertTrue(r['match']);self.assertEqual(r['amount'],'1500.00')
    def test_mismatch(self):
        self.assertFalse(inspect_payment_link('upi://pay?pa=other%40example','demo-college@example')['match'])
    def test_ambiguous_and_unsupported_links(self):
        for link in ['https://example.com','upi://pay?pa=a%40bank&pa=b%40bank','upi://pay?pa=good%40bank&am=NaN','upi://pay?pa=good%40bank&am=-1','upi://pay?pa=good%40bank&cu=USD','upi://pay?pa=good%40bank&am=1.234','upi://pay?pa=good%40bank#hide']:
            with self.subTest(link=link), self.assertRaises(ValueError):inspect_payment_link(link,'good@bank')
    def test_new_pages(self):
        client=app.test_client()
        for path in ['/inspect-payment','/trust-guide','/notices']:
            self.assertEqual(client.get(path).status_code,200)
        with client.session_transaction() as s: csrf=s['csrf']
        response=client.post('/inspect-payment',data={'csrf':csrf,'payment_link':'upi://pay?pa=demo-college%40example&pn=%3Cscript%3Ebad%3C%2Fscript%3E'})
        self.assertEqual(response.status_code,200)
        self.assertIn(b'&lt;script&gt;',response.data)
        self.assertEqual(response.headers['Cache-Control'],'no-store')
        self.assertEqual(client.post('/inspect-payment',data={'payment_link':'upi://pay?pa=bad%40bank'}).status_code,400)

if __name__=='__main__':unittest.main()
