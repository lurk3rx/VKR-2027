from flask import Flask, request, jsonify, render_template
import yaml

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('converter.html')

@app.route('/convert', methods=['POST'])
def convert():
    yaml_text = request.get_data(as_text=True)
    try:
        
        data = yaml.safe_load(yaml_text)
        return jsonify({'result': data})
    except yaml.YAMLError:
        return jsonify({'error': 'YAML содержит неподдерживаемую конструкцию'}), 400
