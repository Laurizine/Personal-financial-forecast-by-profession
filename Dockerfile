FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# App ghi credit_scoring.db và app.log vào thư mục đang chạy,
# nên chạy từ /data (gắn volume) để dữ liệu không mất khi tạo lại container.
# Streamlit không đọc cấu hình trong /app khi chạy từ /data, nên chép vào thư mục home.
RUN useradd --create-home appuser && mkdir /data && chown appuser /data \
    && cp -r /app/.streamlit /home/appuser/.streamlit
USER appuser
WORKDIR /data
VOLUME /data

EXPOSE 8501 8000

# Mặc định chạy giao diện web; docker-compose.yml ghi đè lệnh này cho API.
CMD ["streamlit", "run", "/app/app/ui_streamlit.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
