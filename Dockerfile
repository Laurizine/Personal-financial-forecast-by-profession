FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    TZ=Asia/Ho_Chi_Minh

WORKDIR /app
# requirements.lock khóa đúng các phiên bản đã kiểm tra. Sau khi sửa requirements.txt, tạo lại bằng:
#   uv pip compile --python-version 3.12 --python-platform linux --no-annotate --no-header requirements.txt -o requirements.lock
COPY requirements.lock .
# Cache mount giữ gói đã tải giữa các lần build; chờ lâu hơn để chịu được mạng chậm.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --timeout 120 --retries 10 -r requirements.lock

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
