# Grunnbilde: en liten Linux med Python ferdig installert
FROM python:3.13-slim

WORKDIR /app

# Installer pakkene først, slik at Docker kan gjenbruke dette steget
# når bare koden endres
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Kopier serveren og datasettet inn i bildet
COPY server/ server/
COPY data/ data/

# Skriv utskrift rett til loggen
ENV PYTHONUNBUFFERED=1

EXPOSE 8000
CMD ["python", "server/server.py"]
