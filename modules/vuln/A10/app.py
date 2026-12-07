import os
from flask import Flask, jsonify, render_template, request
app=Flask(__name__)
MODE='vuln'

LEAKED=[]
LIMIT=200

def count_fds():
 try:return len(os.listdir('/proc/self/fd'))
 except OSError:return -1

@app.get('/')
def index():
 return render_template('index.html',title='A10 — Mishandling of Exceptional Conditions',mode=MODE)

@app.get('/api/status')
def status():
 return jsonify(open_fds=count_fds(),leaked=len(LEAKED),limit=LIMIT,mode=MODE)

@app.post('/api/process')
def process():
 if MODE=='vuln':
  if len(LEAKED)>=LIMIT:return jsonify(error='Превышено число открытых файлов', open_fds=count_fds(), leaked=len(LEAKED)),429
  f=open('/dev/null','rb')
  try:
   raise ValueError('Ошибка обработки файла')
  except ValueError:
   LEAKED.append(f) 
   return jsonify(error='Ошибка обработки; ресурс не освобождён',open_fds=count_fds(),leaked=len(LEAKED)),500
 else:
  try:
   with open('/dev/null','rb') as f:
    raise ValueError('Ошибка обработки файла')
  except ValueError:
   return jsonify(error='Ошибка обработки; ресурс освобождён',open_fds=count_fds(),leaked=0),500
