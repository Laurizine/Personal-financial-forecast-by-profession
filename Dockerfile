FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    STREAMLIT_SERVER_FILE_WATCHER_TYPE=none \
    STREAMLIT_SERVER_RUN_ON_SAVE=false \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# App ghi credit_scoring.db và app.log vào thư mục đang chạy,
# nên chạy từ /data (gắn volume) để dữ liệu không mất khi tạo lại container.
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser
WORKDIR /data
VOLUME /data

EXPOSE 8501 8000

# Mặc định chạy giao diện web; docker-compose.yml ghi đè lệnh này cho API.
CMD ["streamlit", "run", "/app/app/ui_streamlit.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
