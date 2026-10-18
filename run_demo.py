"""Explicit local demo launcher. Never use demo credentials on public hosting."""
import os
os.environ['NIJVEX_DEMO']='1'
from app import app
if __name__ == '__main__':
    print('NIJVEX local demo: http://127.0.0.1:5000')
    app.run(host='127.0.0.1',port=5000,debug=False)
