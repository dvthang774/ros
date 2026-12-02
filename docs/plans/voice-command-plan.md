# Voice Command Plan

## Muc tieu

Them kha nang ra lenh bang giong noi vao he thong hien tai ma khong thay doi pipeline robot backend da on dinh:

`Microphone -> Speech-to-Text -> text transcript -> Ollama intent parser -> FastAPI -> ROS`

## Giai doan 1

Su dung Web Speech API tren trinh duyet de nhan dang giong noi, sau do gui transcript vao endpoint `POST /api/commands` hien co.

## Ly do chon cach nay

- KISS: khong can them service STT server-side ngay.
- Giu nguyen FastAPI command service, Ollama parser, va ROS command path.
- Co the trien khai nhanh va test truc tiep tren Web UI.

## Pham vi implementation

- Them nut `Voice Command` tren giao dien web.
- Binh thuong hoa transcript tieng Viet thanh text input.
- Tu dong gui transcript sang backend sau khi nhan dang xong.
- Hien thong bao neu browser khong ho tro speech recognition.

## Gioi han

- Web Speech API phu thuoc trinh duyet.
- STT khong phai do Ollama dam nhiem.
- Chua co upload audio ve backend.
- Chua co buoc xac nhan transcript truoc khi gui lenh.

## Nang cap sau

- Them endpoint `POST /api/voice-command`
- Them STT local/server-side bang Whisper hoac faster-whisper
- Them che do confirm transcript truoc khi publish sang ROS

## Tieu chi hoan thanh

- User bam nut voice.
- Noi lenh tieng Viet.
- Transcript hien tren UI.
- Transcript duoc gui vao backend va di tiep qua Ollama parser nhu text input thuong.
