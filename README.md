# Bot Discord chơi Blackjack

Bot dùng Python (`discord.py`), có hệ thống tiền ảo để đặt cược, dùng lệnh slash (`/blackjack`, `/balance`, `/daily`, `/leaderboard`) và nút bấm (Hit / Stand / Double).

## 1. Tạo Bot Discord và lấy Token

1. Vào [Discord Developer Portal](https://discord.com/developers/applications).
2. Bấm **New Application**, đặt tên (ví dụ "Blackjack Bot") → **Create**.
3. Ở menu bên trái, chọn **Bot** → bấm **Reset Token** (hoặc **Add Bot** nếu chưa có) → **Copy** token này. Giữ bí mật, không chia sẻ cho ai.
4. Trong trang **Bot**, kéo xuống mục **Privileged Gateway Intents**: không cần bật intent nào đặc biệt vì bot chỉ dùng slash command.
5. Vào mục **OAuth2 → URL Generator**:
   - Ở **Scopes**, tick chọn `bot` và `applications.commands`.
   - Ở **Bot Permissions**, tick chọn: `Send Messages`, `Embed Links`, `Read Message History`, `Use Slash Commands`.
   - Copy đường link được tạo ra ở cuối trang.
6. Dán link đó vào trình duyệt, chọn server Discord bạn muốn thêm bot vào (bạn cần quyền quản lý server) → **Authorize**.

## 2. Cài đặt môi trường chạy bot

Yêu cầu: Python 3.10 trở lên.

```bash
cd blackjack_bot
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 3. Cấu hình Token

Đổi tên file `.env.example` thành `.env`, rồi mở ra dán token đã copy ở bước 1:

```
DISCORD_TOKEN=token_that_ban_vua_copy
```

## 4. Chạy bot

```bash
python bot.py
```

Nếu thấy dòng `Đã đăng nhập với tên ...` là bot đã chạy thành công. Vào server Discord, gõ `/` để thấy các lệnh của bot (có thể mất 1-2 phút để Discord đồng bộ lệnh lần đầu).

## 5. Các lệnh có sẵn

| Lệnh | Mô tả |
|---|---|
| `/blackjack bet:<số tiền>` | Bắt đầu ván Blackjack với số tiền cược, hiện nút Hit/Stand/Double |
| `/balance` | Xem số dư tiền ảo hiện tại |
| `/daily` | Nhận 200 tiền thưởng mỗi 24 giờ |
| `/leaderboard` | Xem bảng xếp hạng 10 người giàu nhất |

## Ghi chú

- Người chơi mới bắt đầu với **1000** tiền ảo.
- Blackjack tự nhiên (2 lá đầu = 21) trả thưởng 3:2.
- Dealer rút bài cho đến khi đạt từ 17 điểm trở lên.
- Dữ liệu số dư được lưu trong file `economy.json`, tự tạo khi bot chạy lần đầu. Nếu muốn dùng database thật (ví dụ cho nhiều server lớn), có thể thay `economy.py` bằng SQLite hoặc PostgreSQL sau này.
- Mỗi người chỉ chơi được 1 ván tại một thời điểm để tránh gian lận.

## Chạy bot 24/7

Muốn bot chạy liên tục kể cả khi tắt máy, bạn có thể deploy lên các dịch vụ như Railway, Render, hoặc một VPS nhỏ và chạy bằng `pm2` hoặc `systemd` để tự khởi động lại khi có lỗi.
