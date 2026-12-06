# Construit depuis la racine du projet : docker build -f api/Dockerfile -t churn-api .
FROM python:3.11-slim
WORKDIR /app

# 1. Dependances d'abord : cette couche ne change presque jamais -> reutilisee depuis le cache
COPY api/requirements.txt .
RUN pip install --no-cache-dir --timeout 180 --retries 10 -r requirements.txt

# 2. Le code et le modele de repli ensuite : seules ces couches sont reconstruites quand on modifie le code
COPY params.yaml .
COPY src/ ./src/
COPY api/ ./api/
COPY models/model.joblib models/reference.csv models/infos.json ./models/

# Jamais root ; aucune cle dans l'image (API_KEY fournie au lancement)
RUN useradd --create-home app && mkdir -p logs && chown app logs
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
