from flask import Flask, request, jsonify, render_template
import yaml
import json

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('converter.html')

@app.route('/convert', methods=['POST'])
def convert():
    yaml_text = request.data.decode('utf-8')
    try:
        data = yaml.safe_load(yaml_text, Loader=yaml.Loader)
        return jsonify({'result': data})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)