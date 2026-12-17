FROM python:3.10-slim
WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/main.py backend/
COPY logic/__init__.py logic/game.py logic/
COPY logic/search/*.py logic/search/

EXPOSE 5050
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "5050"]
