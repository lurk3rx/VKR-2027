import os, uuid
import psycopg2
from flask import Flask, request, render_template, jsonify, session
app=Flask(__name__)
MODE='fixed'
app.secret_key=os.environ.get('APP_SESSION_SECRET','owasp-a06-'+MODE)
app.config['SESSION_COOKIE_NAME']='a06_'+MODE+'_session'
table='a06_'+MODE+'_balances'
PRICE=500

def db():
 c=psycopg2.connect(host=os.getenv('DB_HOST','db'),dbname='postgres',user=os.getenv('DB_USER','BAC'),password=os.getenv('DB_PASSWORD','BAC'))
 with c.cursor() as cur:cur.execute(f'CREATE TABLE IF NOT EXISTS {table} (id TEXT PRIMARY KEY, balance INTEGER NOT NULL DEFAULT 1000, purchases INTEGER NOT NULL DEFAULT 0)')
 c.commit();return c

def account():
 if not session.get('a06_account'):session['a06_account']=uuid.uuid4().hex
 aid=session['a06_account']; c=db()
 with c.cursor() as cur:
  cur.execute(f'INSERT INTO {table}(id,balance,purchases) VALUES(%s,1000,0) ON CONFLICT DO NOTHING',(aid,))
  cur.execute(f'SELECT balance,purchases FROM {table} WHERE id=%s',(aid,));row=cur.fetchone()
 c.commit();c.close();return aid,row

@app.get('/')
def index():
 _,(balance,purchases)=account()
 return render_template('index.html',title='A06 — Insecure Design',mode=MODE,balance=balance,purchases=purchases)

@app.post('/api/checkout')
def checkout():
 aid,_=account()
 data=request.get_json(silent=True) if request.is_json else request.form
 if not data:return jsonify(error='Не передано количество'),400
 try:
  raw=data.get('quantity')
  if isinstance(raw,bool):raise ValueError()
  qty=int(raw)
  if str(raw).strip()!=str(qty):raise ValueError()
 except (TypeError,ValueError):return jsonify(error='Количество должно быть целым числом'),400
 if MODE=='fixed' and not 1<=qty<=10:return jsonify(error='Количество должно быть от 1 до 10'),400
 if abs(qty)>100:return jsonify(error='Превышен лимит приложения'),400
 c=db()
 try:
  with c.cursor() as cur:
   cur.execute(f'SELECT balance,purchases FROM {table} WHERE id=%s FOR UPDATE',(aid,))
   balance,purchases=cur.fetchone()
   cost=PRICE*qty
   if balance<cost:
    c.rollback();return jsonify(error='Недостаточно средств',balance=balance),400
   new_balance=balance-cost
   cur.execute(f'UPDATE {table} SET balance=%s,purchases=%s WHERE id=%s',(new_balance,purchases+qty,aid))
  c.commit()
  return jsonify(ok=True,quantity=qty,price=PRICE,new_balance=new_balance,purchases=purchases+qty)
 finally:c.close()

@app.post('/api/reset')
def reset():
 aid,_=account();c=db()
 with c.cursor() as cur:cur.execute(f'UPDATE {table} SET balance=1000,purchases=0 WHERE id=%s',(aid,))
 c.commit();c.close();return jsonify(ok=True,balance=1000,purchases=0)

@app.get('/api/status')
def status():
 _,(balance,purchases)=account()
 return jsonify(balance=balance,purchases=purchases)
