FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py database.py gunicorn.conf.py ./

# No Compose, a API só atende depois que a carga local termina sem erro.
# No Render (DATABASE_URL definida), o banco do Neon já foi carregado manualmente
# uma única vez, e a pasta db/ com os dados brutos não existe no container.
CMD ["sh", "-c", "if [ -z \"$DATABASE_URL\" ]; then python db/bootstrap.py || exit 1; fi; exec gunicorn --config gunicorn.conf.py app:app"]
