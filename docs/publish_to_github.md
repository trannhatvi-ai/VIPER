# Publish onevoice-ai lên GitHub

Script tự động hoá: [`scripts/publish_to_github.ps1`](../scripts/publish_to_github.ps1)

## Yêu cầu

- Windows + PowerShell
- Git đã cài: <https://git-scm.com/download/win>
- (Khuyến nghị) GitHub CLI: `winget install --id GitHub.cli` rồi `gh auth login`

## Cách chạy nhanh

Mở **PowerShell** ở thư mục gốc dự án:

```powershell
cd D:\AI_thucchien\VSF\onevoice-ai
powershell -ExecutionPolicy Bypass -File scripts\publish_to_github.ps1
```

Script sẽ thực hiện 7 bước, hỏi xác nhận ở từng bước quan trọng:

1. **Backup** toàn bộ thư mục sang `..\onevoice-ai-backup-<timestamp>` bằng `robocopy`.
2. **Quét file lớn** (> 50MB). Nếu có file > 100MB sẽ cảnh báo phải bỏ vào `.gitignore` trước khi push.
3. **Xóa `.git`** cũ và `git init` lại branch `main`.
4. **`git add .`** và verify không có file `.wav/.mp3/.pt/.bin/...` nào bị stage (tránh lỗi GitHub block).
5. **Commit** với message `"Initial commit: OneVoice AI Phase 1 (ASR benchmark)"`.
6. **Setup remote** — script sẽ hỏi URL repo GitHub bạn đã tạo trống.
7. **`git push -u origin main`** — dùng `gh` nếu có, hoặc credential helper của Git.

## Tham số tuỳ chọn

```powershell
# Truyền sẵn URL để khỏi nhập tay
.\scripts\publish_to_github.ps1 -RemoteUrl https://github.com/<user>/<repo>.git

# Đổi commit message
.\scripts\publish_to_github.ps1 -CommitMessage "Phase 1 release"

# Bỏ qua backup (đã backup từ trước)
.\scripts\publish_to_github.ps1 -SkipBackup

# Chế độ tự động, không hỏi xác nhận (cẩn thận!)
.\scripts\publish_to_github.ps1 -Force -RemoteUrl https://github.com/<user>/<repo>.git

# Đổi tên branch
.\scripts\publish_to_github.ps1 -BranchName master
```

## Trước khi chạy: tạo repo trống trên GitHub

1. Vào <https://github.com/new>
2. **Repository name**: `onevoice-ai` (hoặc tên tuỳ ý)
3. Chọn **Public**
4. **KHÔNG** tick "Add a README", "Add .gitignore", "Choose a license" — phải để repo trống hoàn toàn
5. Click **Create repository**
6. Copy URL HTTPS dạng `https://github.com/<username>/onevoice-ai.git`

## Khi gặp lỗi

| Lỗi | Cách xử lý |
|---|---|
| `Authentication failed` | Chạy `gh auth login` rồi chạy lại script. Hoặc tạo PAT ở <https://github.com/settings/tokens> và dùng làm password khi git hỏi. |
| `File X exceeds 100MB` | Thêm pattern của file đó vào `.gitignore`, xoá khỏi disk nếu không cần, rồi chạy lại script. |
| `remote origin already exists` | Script đã xử lý — sẽ tự `git remote set-url`. |
| `git: command not found` | Cài Git từ <https://git-scm.com/download/win> rồi mở PowerShell mới. |
| Script bị block bởi execution policy | Dùng `powershell -ExecutionPolicy Bypass -File scripts\publish_to_github.ps1` (đã có sẵn trong lệnh ở trên). |

## Khôi phục từ backup

Nếu chạy xong mà thấy có vấn đề:

```powershell
cd D:\AI_thucchien\VSF
# Xoá thư mục hỏng
Remove-Item -Recurse -Force onevoice-ai
# Đổi tên backup về vị trí cũ
Rename-Item onevoice-ai-backup-<timestamp> onevoice-ai
```

## Những gì sẽ KHÔNG bị push lên GitHub

Dựa theo `.gitignore` hiện tại:

- Toàn bộ `audio/`, `dolly_audio_100_samples/`, `models/`, `.cache/`, `.venv/`
- Mọi file `*.wav`, `*.mp3`, `*.pt`, `*.bin`, `*.safetensors`, `*.onnx`, ...
- `benchmark/outputs/`, `benchmark/phase1_manifest*.csv`, `benchmark/**/audio/`
- File IDE/OS (`.vscode/`, `.idea/`, `.DS_Store`, `Thumbs.db`)
- Secrets (`.env`, `*.key`, `*.pem`)

Code (`app/`, `docs/`, `benchmark/domain_safety/manifest.csv`, `README.md`, `requirements.txt`, ...) sẽ được push bình thường.
