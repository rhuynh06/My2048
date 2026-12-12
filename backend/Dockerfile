FROM python:3.10-slim
WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/main.py backend/
COPY python_version/__init__.py python_version/game.py python_version/
COPY python_version/search/*.py python_version/search/

EXPOSE 5050
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "5050"]
