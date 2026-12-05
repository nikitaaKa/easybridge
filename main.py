from pathlib import Path
import socket
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
import qrcode
import uvicorn

app = FastAPI()

DOWNLOAD_DIR = Path(__file__).resolve().parent / "downloaded"


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def save_to_pc_folder(filename, data):
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name or "unnamed"
    target = DOWNLOAD_DIR / safe_name

    counter = 1
    while target.exists():
        target = DOWNLOAD_DIR / f"{target.stem}_{counter}{target.suffix}"
        counter += 1

    target.write_bytes(data)
    return target.name


HTML_PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Easy Bridge</title>
<style>
  * { box-sizing: border-box; border-radius: 0 !important; }
  body {
    background: #000000;
    color: #ffffff;
    font-family: monospace;
    margin: 0;
    padding: 20px;
    max-width: 600px;
  }
  h1 {
    font-size: 20px;
    margin: 0 0 20px 0;
    padding-bottom: 10px;
    border-bottom: 1px solid #ffffff;
    text-transform: uppercase;
  }
  .upload-box {
    border: 1px solid #ffffff;
    padding: 15px;
    display: flex;
    flex-direction: column;
    gap: 15px;
  }
  input[type="file"] {
    color: #ffffff;
    font-family: monospace;
  }
  button {
    background: #000000;
    color: #ffffff;
    border: 1px solid #ffffff;
    padding: 12px;
    font-family: monospace;
    font-size: 16px;
    cursor: pointer;
    text-transform: uppercase;
  }
  button:hover, button:active {
    background: #ffffff;
    color: #000000;
  }
  button:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
  .status {
    border: 1px solid #ffffff;
    padding: 12px 15px;
    margin-top: 20px;
    display: none;
    word-break: break-all;
  }
</style>
</head>
<body>
  <h1>Easy Bridge</h1>

  <div class="upload-box">
    <input type="file" id="fileInput" multiple>
    <button id="sendBtn" onclick="uploadFiles()">Отправить</button>
  </div>

  <div id="statusBox" class="status"></div>

  <script>
    async function uploadFiles() {
      const input = document.getElementById('fileInput');
      const btn = document.getElementById('sendBtn');
      const statusBox = document.getElementById('statusBox');

      if (!input.files.length) return;

      const formData = new FormData();
      for (const file of input.files) {
        formData.append('files', file);
      }

      btn.disabled = true;
      btn.textContent = 'Отправка...';
      statusBox.style.display = 'none';

      try {
        const res = await fetch('/upload', { method: 'POST', body: formData });
        const data = await res.json();

        input.value = '';
        statusBox.textContent = 'Загружено (' + data.saved.length + '): ' + data.saved.join(', ');
        statusBox.style.display = 'block';
      } catch (e) {
        statusBox.textContent = 'Ошибка';
        statusBox.style.display = 'block';
      } finally {
        btn.disabled = false;
        btn.textContent = 'Отправить';
      }
    }
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(content=HTML_PAGE)


@app.post("/upload")
async def upload(files: list[UploadFile] = File(...)):
    saved_names = []
    for f in files:
        content = await f.read()
        saved_name = save_to_pc_folder(f.filename or "unnamed", content)
        saved_names.append(saved_name)
        print(f"[+] Сохранено: {DOWNLOAD_DIR / saved_name}")

    return JSONResponse({"status": "ok", "saved": saved_names})


if __name__ == "__main__":
    ip = get_local_ip()
    port = get_free_port()
    url = f"http://{ip}:{port}"

    print("\nОтсканируйте QR-код с телефона (устройства должны быть в одной Wi-Fi сети):\n")
    qr = qrcode.QRCode(border=1)
    qr.add_data(url)
    qr.make(fit=True)
    qr.print_ascii(invert=True)

    print(f"\nАдрес:            {url}")
    print(f"Папка сохранения: {DOWNLOAD_DIR}")
    print("Ctrl+C для остановки.\n")

    uvicorn.run(app, host="0.0.0.0", port=port, log_level="error")
