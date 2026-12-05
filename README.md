# mあzii N3 · Ứng dụng Luyện thi JLPT N3 (Streamlit Community Cloud)

Ứng dụng web luyện thi **JLPT N3** phong cách **Mazii** được đóng gói sẵn để chạy ngay trên **Streamlit Community Cloud** (miễn phí, không cần cài server riêng) cũng như chạy cục bộ trên Windows / macOS / Linux.

## ✨ Tính năng chính

1. **📝 Thi thử (`Thi thử JLPT N3`)**
   - **205 đề thi** chia theo 4 tab: **JLPT Full Mock (9 đề)** (gồm các đề chính thức `07/2016`, `12/2016`, `07/2017`, `07/2010` và 5 bộ Full Mock), **Đề nghe (9 đề)** (gồm `07/2018`, `12/2021`, `07/2023` chính thức), **Đề theo kỹ năng**, và **Tất cả đề**.
   - Giao diện phòng thi 2 cột chuẩn Mazii: chuyển nhanh 3 phần `文字・語彙` / `文法・読解` / `聴解`, hiển thị gạch chân `<u>` chuẩn JLPT, khung ghép sao `★`, bài đọc ghép đoạn kèm **ảnh thông báo M7 chính thức**, **Audio MP3 + tranh minh họa nghe hiểu gốc**, cùng bản đồ trạng thái câu hỏi 5 cột bên phải.
   - Chấm điểm chuẩn **3 cột JLPT N3** (`Kiến thức ngôn ngữ /60`, `Đọc hiểu /60`, `Nghe hiểu /60`, tổng `/180`, kiểm tra điểm liệt `< 19` và chuẩn đỗ `≥ 95/180`), giải thích chi tiết tiếng Việt, phân tích từng phương án, transcript nghe và tự động lưu câu sai vào Sổ tay câu sai.
2. **📚 Học tập & FlashCard**
   - 4 thẻ thống kê mức độ nhớ chuẩn Mazii (`Chưa thuộc`, `Thuộc lơ mơ`, `Thuộc kha khá`, `Thuộc lâu lâu`) + **8 bộ thẻ từ vựng N3** (`Tất cả từ vựng N3`, `N3 Bổ sung`, `Hán Việt`, `Thuần Nhật`, `Katakana`, `Phó từ`, `Từ láy`, `Sổ tay đã lưu`).
   - Thẻ **FlashCard viền xanh hoàng gia Mazii** có lật thẻ xem nghĩa/ví dụ, phát âm tiếng Nhật (tự động dùng gTTS MP3 + Web Speech API `ja-JP` trên Cloud), nút `Hoàn tác / Chưa thuộc / Lơ mơ / Đã thuộc` cập nhật SM-2.
3. **🔍 Tra cứu (`Chi tiết từ`)**
   - Tra cứu siêu tốc FTS5 trên **23,710 từ vựng**, **10,348 Hán tự**, và **415 mẫu ngữ pháp N3**.
   - Tab **Hán tự** hiển thị âm Hán Việt, Kunyomi (xanh) / Onyomi (đỏ), số nét / JLPT / bộ thủ, **sơ đồ nét viết KanjiVG nhiều màu đánh số** kèm thanh trượt xem từng nét, nghĩa và từ ghép liên quan.
4. **⚡ Luyện kỹ năng & 📊 Tổng quan / Sổ tay câu sai**
   - Tạo nhanh bài luyện tập 5 / 10 / 20 câu theo từng kỹ năng (`Kanji`, `Từ vựng`, `Ngữ pháp`, `Ghép sao ★`, `Đọc hiểu`, `Nghe hiểu`), chấm đáp án tức thì và ôn lại câu làm sai cho đến khi thành thạo.

---

## 💻 Chạy cục bộ (Local)

```powershell
# Kích hoạt môi trường ảo (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Cài đặt thư viện (nếu chưa cài)
pip install -r requirements.txt

# Khởi chạy giao diện Streamlit
streamlit run streamlit_app.py
```

Mở trình duyệt tại `http://localhost:8501`.

> **Ghi chú:** File `requirements.txt` đã được tối ưu gọn nhẹ cho Linux Python 3.11/3.12 trên Streamlit Community Cloud. Nếu bạn muốn chạy thêm pipeline nạp dữ liệu OCR/Whisper cục bộ của FastAPI backend, dùng `pip install -r requirements-local.txt`.

---

## 🚀 Đưa lên GitHub & Triển khai trên Streamlit Community Cloud

### 1. Kiểm tra dung lượng trước khi push
File `.gitignore` đã tự động loại trừ `.venv/`, `frontend/node_modules/`, `frontend/dist/`, `data/n3_exam_hub.backup.db`, `data/raw_web/`, `data/staging/`, `data/local_inventory.json`, `data/ingestion_report.json`, `*.db-wal`, `*.db-shm`, `__pycache__/`, `.pytest_cache/`.
- **Số file commit:** 385 file (bao gồm `data/n3_exam_hub.db`, 46 ảnh đề thi trong `data/processed_media/images/`, và 233 file nghe MP3 trong `data/processed_audio/`).
- **Tổng dung lượng:** ~336.72 MB.
- **File lớn nhất:** `data/n3_exam_hub.db` (**34.66 MB** — hoàn toàn dưới giới hạn 100 MB/file của GitHub, không cần Git LFS).

### 2. Push lên GitHub (Copy-paste trong PowerShell tại thư mục dự án)

Tạo một repository trống trên GitHub (ví dụ `https://github.com/<USERNAME>/n3-mazii-streamlit.git`), sau đó chạy:

```powershell
cd d:\project\n3-mazii-local
git init
git add .
git status
git commit -m "Deploy Mazii N3 Streamlit web app"
git branch -M main
git remote add origin https://github.com/<USERNAME>/n3-mazii-streamlit.git
git push -u origin main
```

### 3. Deploy miễn phí lên Streamlit Community Cloud

1. Truy cập [https://share.streamlit.io](https://share.streamlit.io) và đăng nhập bằng tài khoản GitHub của bạn.
2. Nhấn **Create app** → **Deploy a public app from GitHub** (hoặc **Yup, I have an app**).
3. Chọn các thông số:
   - **Repository:** `<USERNAME>/n3-mazii-streamlit`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app.py`
   - **Python version (Advanced settings):** `3.11` hoặc `3.12`
4. Nhấn **Deploy!** — Ứng dụng sẽ tự động cài `requirements.txt`, đọc `data/n3_exam_hub.db` và toàn bộ ảnh/audio từ repository, không cần thiết lập biến môi trường hay secrets nào.
