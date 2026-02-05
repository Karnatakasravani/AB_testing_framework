FROM python:3.10

WORKDIR /app

COPY requirements.txt .

# Upgrade pip and increase timeout + no cache
RUN pip install --upgrade pip \
    && pip install --default-timeout=100 --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "src/analysis.py"]
