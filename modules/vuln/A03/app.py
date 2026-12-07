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
        
        
        data = yaml.load(yaml_text, Loader=yaml.FullLoader)
        return jsonify({'result': data})
    except Exception as exc:
        return jsonify({'error': str(exc)}), 400
