# Dự báo khả năng tài chính cá nhân theo ngành nghề

Hệ thống ước tính điểm tín dụng (300–850), xếp loại hồ sơ và giải thích bằng tiếng Việt yếu tố nào đang kéo điểm lên hoặc xuống. Hệ thống kết hợp ba phần:

- **Hệ luật** (suy diễn tiến): phân mức từng yếu tố và xếp loại theo điểm.
- **Mô hình Bayesian** (BayesianRidge): tính điểm tín dụng.
- **Google Gemini**: viết phần giải thích, không tham gia chấm điểm.

> Đây là đồ án môn học dùng dữ liệu giả lập. Không dùng kết quả để ra quyết định tài chính thật.

| Nhập thông tin | Kết quả |
|---|---|
| ![Màn hình nhập thông tin](docs/images/nhap-lieu.png) | ![Điểm tín dụng và các yếu tố ảnh hưởng](docs/images/ket-qua.png) |

## Chạy bằng Docker

Cách này dùng được trên cả macOS và Windows, không cần cài Python.

### 1. Chuẩn bị

| | macOS | Windows 10/11 |
|---|---|---|
| **Docker Desktop** | [Bản cho Mac](https://docs.docker.com/desktop/setup/install/mac-install/): chọn đúng Apple silicon hoặc Intel | [Bản cho Windows](https://docs.docker.com/desktop/setup/install/windows-install/): dùng WSL 2 theo mặc định của trình cài đặt |
| **Git** | Chạy `xcode-select --install` nếu chưa có | [Git for Windows](https://git-scm.com/download/win) |
| **Cửa sổ lệnh** | Terminal | PowerShell |

Mở Docker Desktop và chờ đến khi báo Docker đang chạy rồi mới làm tiếp.

Phần giải thích cần một Gemini API key, tạo tại [Google AI Studio](https://aistudio.google.com/apikey). Không có key thì hệ thống vẫn chấm điểm bình thường, chỉ thiếu phần giải thích.

### 2. Tải dự án

Giống nhau trên macOS và Windows:

```bash
git clone https://github.com/Laurizine/Personal-financial-forecast-by-profession.git
cd Personal-financial-forecast-by-profession
```

### 3. Tạo file `.env` và điền key

**macOS (Terminal)**

```bash
cp .env.example .env
open -e .env
```

**Windows (PowerShell)**

```powershell
Copy-Item .env.example .env
notepad .env
```

Dán key ngay sau dấu `=`, không có dấu cách hay dấu ngoặc kép, rồi lưu lại:

```text
GOOGLE_API_KEY=key_của_bạn
```

File `.env` đã được Git bỏ qua. Không gửi key cho người khác và không đưa key vào code.

### 4. Khởi động

Giống nhau trên macOS và Windows:

```bash
docker compose up -d --build
```

Lần đầu mất vài phút để tải thư viện. Khi xong, mở:

- **Giao diện web:** http://localhost:8501
- **API (Swagger UI):** http://localhost:8000/docs

### Các lệnh thường dùng

Chạy trong thư mục dự án, giống nhau trên macOS và Windows.

| Việc cần làm | Lệnh |
|---|---|
| Bật, hoặc nạp lại sau khi sửa `.env` | `docker compose up -d` |
| Build lại sau khi sửa code | `docker compose up -d --build` |
| Xem trạng thái | `docker compose ps` |
| Xem log (Ctrl + C để thoát) | `docker compose logs -f web` |
| Tắt, vẫn giữ lịch sử | `docker compose down` |
| Tắt và **xóa toàn bộ lịch sử** | `docker compose down -v` |

Cập nhật lên bản mới nhất:

```bash
git pull
docker compose up -d --build
```

## Cách sử dụng

1. Ở tab **Chấm điểm**, nhập thông tin. Các khoản tiền tính theo **triệu đồng**, ví dụ `20` là 20 triệu.
2. Bấm **Xem điểm tín dụng** để xem điểm, xếp loại và số điểm từng yếu tố cộng hoặc trừ.
3. Xem thêm ở ba tab bên dưới: **Giải thích** (Gemini), **Cách suy luận** (biểu đồ và luật đã dùng), **Dữ liệu**.

### Lịch sử tra cứu

Mỗi lượt chấm điểm được lưu lại, kể cả khi đóng trình duyệt hay khởi động lại máy.

- **Trên web:** tab **Lịch sử tra cứu** cho phép đọc lại phần giải thích và tải file CSV.
- **Trên máy:** `lich_su/lich_su_tra_cuu.db` được cập nhật sau mỗi lượt, mở bằng [DB Browser for SQLite](https://sqlitebrowser.org). Đây là bản sao để xem, sửa trong đó không ảnh hưởng đến web.

### Quyền riêng tư

- Thông tin bạn nhập, gồm nghề nghiệp, thu nhập, chi tiêu và nợ, được gửi tới Gemini để viết phần giải thích. Để trống `GOOGLE_API_KEY` nếu không muốn gửi.
- Web và API chỉ mở được từ chính máy đang chạy. Hệ thống chưa có đăng nhập, nên ai dùng máy đó cũng xem được lịch sử.

### Gọi API

`POST http://localhost:8000/explain` với nội dung:

```json
{
  "job": "Kỹ sư",
  "income_monthly": 20000000,
  "expense_monthly": 10000000,
  "debt_amount": 5000000,
  "late_payments_12m": 0,
  "credit_history_length_years": 5,
  "new_credit_accounts": 1,
  "credit_mix": "good"
}
```

API nhận tiền theo **VND**, và `credit_mix` là `good`, `fair` hoặc `poor`. Hồ sơ trên đạt 715 điểm, loại `fair`. Cách thử nhanh nhất là dùng trang Swagger UI ở trên.

## Cách chấm điểm

1. **Luật R1–R18** phân mức từng yếu tố. Ví dụ, nợ dưới 0,3 thu nhập tháng là thấp, từ 0,3 đến dưới 0,6 là trung bình, từ 0,6 là cao.
2. **BayesianRidge** tính một điểm duy nhất từ mức nợ, lịch sử tín dụng, cơ cấu tín dụng, số lần trả chậm và số tài khoản mới.
3. **Luật R19–R24** xếp loại theo điểm:

| Điểm | Xếp loại |
|---|---|
| Từ 750 | Tốt (`good`) |
| 650–749 | Trung bình (`fair`) |
| Dưới 650 | Kém (`bad`) |

### Giới hạn

- Dữ liệu gồm 999 hồ sơ giả lập, điểm được tính từ một công thức cố định. Mô hình khớp 100% nhãn khi kiểm định chéo vì học lại được công thức đó. Con số này **không phải độ chính xác ngoài thực tế**.
- Nghề nghiệp và chi tiêu chưa ảnh hưởng đến điểm, chỉ được nhắc đến trong phần giải thích.
- Dữ liệu chỉ có thu nhập khoảng 3–30 triệu và nợ đến khoảng 1,2 lần thu nhập tháng. Hồ sơ nằm ngoài phạm vi này sẽ có cảnh báo.

## Cấu hình

Đặt trong file `.env`, sau đó chạy `docker compose up -d` để áp dụng.

| Biến | Ý nghĩa | Giá trị trong `.env.example` |
|---|---|---|
| `GOOGLE_API_KEY` | Gemini API key | trống |
| `GEMINI_MODEL` | Model Gemini dùng để viết giải thích | `gemini-3.5-flash-lite` |
| `LLM_MIN_INTERVAL_SEC` | Số giây tối thiểu giữa hai lần chấm điểm trên web | `5` |

## Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| `failed to connect to the docker API` hoặc `Cannot connect to the Docker daemon` | Mở Docker Desktop, chờ khởi động xong rồi chạy lại lệnh |
| Windows: Docker Desktop báo lỗi WSL | Mở PowerShell bằng quyền quản trị, chạy `wsl --update`, rồi khởi động lại máy |
| `port is already allocated` | Cổng 8501 hoặc 8000 đang bị chiếm. Tắt chương trình đó, hoặc sửa số cổng ở giữa trong `docker-compose.yml`, ví dụ `127.0.0.1:8502:8501` |
| Lỗi `Read timed out` khi build | Mạng chậm. Chạy lại `docker compose up -d --build`, các gói đã tải xong sẽ được dùng lại |
| `GOOGLE_API_KEY missing` | Kiểm tra key trong `.env`, rồi chạy `docker compose up -d` |
| `API key not valid` | Key sai hoặc đã bị xóa. Tạo key mới và cập nhật `.env` |
| `Gemini rate-limit exceeded` | Hết hạn mức tạm thời. Chờ một lúc rồi bấm lại |
| Gemini báo không tìm thấy model | Model đã ngừng. Đổi `GEMINI_MODEL` theo [danh sách hiện có](https://ai.google.dev/gemini-api/docs/models) |

## Dành cho người phát triển

Build image trước bằng `docker compose build`. Các lệnh dưới đây chạy được trong cả Terminal và PowerShell.

**Chạy bộ kiểm thử** (không gọi Gemini, không đụng đến lịch sử):

```bash
docker run --rm -u root credit-scoring sh -c "pip install -q pytest httpx && cd /app && python -m pytest tests -q"
```

**Huấn luyện lại mô hình** sau khi đổi dữ liệu hoặc luật, kết quả ghi vào `inference/model.pkl`:

```bash
docker run --rm -u root -v "${PWD}:/src" -w /src -e PYTHONPATH=/src credit-scoring python run.py train
```

Sau đó chạy `docker compose up -d --build` để dùng mô hình mới.

### Cấu trúc dự án

```text
├── app/
│   ├── ui_streamlit.py          # Giao diện web
│   ├── ui_components.py         # Thang điểm, biểu đồ yếu tố, nhãn tiếng Việt
│   ├── ui_effects.css, .js      # Hiệu ứng và tương tác chuột
│   ├── api.py                   # REST API (FastAPI)
│   ├── controller.py            # Điều phối: chấm điểm, gọi Gemini, ghi lịch sử
│   ├── database.py              # SQLite: lịch sử và cache lời giải thích
│   └── utils.py                 # Giới hạn log lặp lại
├── knowledge/
│   ├── rules.py                 # 24 luật và các ngưỡng
│   └── rule_engine.py           # Máy suy diễn tiến
├── inference/
│   ├── reasoning_manager.py     # Luồng chung: luật → điểm → xếp loại
│   ├── bayesian_model.py        # Mô hình BayesianRidge
│   └── model.pkl                # Mô hình đã huấn luyện
├── llm/explanation_service.py   # Prompt và gọi Gemini
├── visualization/causal_graph.py # Biểu đồ nhân quả
├── config/settings.py           # Đường dẫn dữ liệu và mô hình
├── Dataset/                     # Dữ liệu giả lập và notebook tạo dữ liệu
├── reports/                     # Báo cáo và slide
├── tests/                       # Bộ kiểm thử
├── env/                         # Script đặt key khi chạy trên Windows không dùng Docker
├── .streamlit/config.toml       # Màu sắc và phông chữ
├── Dockerfile, docker-compose.yml
├── requirements.txt             # Thư viện trực tiếp
├── requirements.lock            # Phiên bản chính xác dùng trong Docker
├── flow.txt                     # Mô tả luồng xử lý chi tiết
└── run.py                       # Huấn luyện và dự đoán bằng dòng lệnh
```
