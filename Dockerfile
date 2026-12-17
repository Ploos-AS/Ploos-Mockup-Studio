FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home renderer
COPY renderer ./renderer
USER renderer
ENTRYPOINT ["python","-m","renderer"]
