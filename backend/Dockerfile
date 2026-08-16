FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Les dependances en premier : cette couche est reutilisee tant que
# requirements.txt ne change pas, ce qui evite de tout reinstaller a
# chaque modification du code.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY . .

# L'application ne tourne pas en root : si le conteneur est compromis,
# l'attaquant herite d'un compte sans privileges.
RUN useradd --create-home --shell /bin/bash appuser \
    && mkdir -p /app/instance/attestations \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "run:app"]