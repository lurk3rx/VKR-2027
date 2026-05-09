FROM python:3.9-alpine
RUN echo "CTF{y4ml_supply_chain_f41l}" > /flag.txt
WORKDIR /app
COPY app.py .
COPY templates/ templates/
COPY static/ static/
RUN pip install Flask==2.0.1 Werkzeug==2.0.3 PyYAML==6.0.3
EXPOSE 5000
CMD ["python", "app.py"]