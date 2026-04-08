FROM python:3.11-slim

LABEL maintainer="jaime.farfan@ejemplo.com"
LABEL description="Consulta de miembros de mesa por DNI"

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
ENV USE_MOCK_SOURCE=true

EXPOSE 5000

CMD ["python", "app.py"]
