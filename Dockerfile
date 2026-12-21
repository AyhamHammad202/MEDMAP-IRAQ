FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
WORKDIR /app/Scripts
CMD ["sh","-c","exec python -m streamlit run app.py --server.headless=true --server.address=0.0.0.0 --server.port=${PORT:-8501} --browser.gatherUsageStats=false"]
