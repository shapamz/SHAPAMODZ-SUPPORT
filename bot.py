import os
import threading
from flask import Flask
import telebot

SUPPORT_BOT_TOKEN = os.environ.get("SUPPORT_BOT_TOKEN", "").strip()
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))
SHOP_NAME = os.environ.get("SHOP_NAME", "SHAPA MODZ SHOP").strip()

if not SUPPORT_BOT_TOKEN:
    raise RuntimeError("SUPPORT_BOT_TOKEN табылмады!")
if not ADMIN_ID:
    raise RuntimeError("ADMIN_ID табылмады!")

bot = telebot.TeleBot(SUPPORT_BOT_TOKEN)
app = Flask(__name__)


@app.route("/")
def health():
    return "Support bot is running", 200


def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)


def get_user_label(user):
    name = (user.first_name or "") + (" " + user.last_name if user.last_name else "")
    name = name.strip() or "Без имени"
    uname = f"@{user.username}" if user.username else "нет username"
    return f"{name} ({uname}) | ID: `{user.id}`"


def extract_target_user_id(message):
    if message.reply_to_message:
        src = message.reply_to_message.text or message.reply_to_message.caption or ""
        for line in src.splitlines():
            if "ID:" in line:
                part = line.split("ID:", 1)[1].replace("`", "").strip()
                digits = "".join(ch for ch in part.split()[0] if ch.isdigit())
                if digits:
                    return int(digits)
    return None


@bot.message_handler(commands=["start"])
def cmd_start(message):
    user = message.from_user
    name = user.first_name or "друг"
    text = (
        f"👋 *Здравствуйте, {name}!*\n\n"
        f"Это бот тех-поддержки *{SHOP_NAME}*.\n\n"
        f"🆔 *Ваш Telegram ID:* `{user.id}`\n"
        f"Он нужен, чтобы администратор мог быстро найти ваш запрос.\n\n"
        f"Просто напишите сюда, что у вас случилось. Можно отправлять текст, "
        f"фото, видео и файлы — мы постараемся ответить в ближайшее время.\n\n"
        f"⚠️ *Пожалуйста, не отправляйте спам и сообщения не по теме — за это можно получить блокировку.*"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown")


@bot.message_handler(commands=["reply"])
def cmd_reply(message):
    if message.from_user.id != ADMIN_ID:
        return

    parts = (message.text or "").split(maxsplit=2)
    if len(parts) < 3 or not parts[1].isdigit():
        bot.send_message(
            message.chat.id,
            "Қолдану: `/reply 123456789 Сәлем, көмектесемін`",
            parse_mode="Markdown",
        )
        return

    target_id = int(parts[1])
    reply_text = parts[2]
    try:
        bot.send_message(
            target_id,
            f"💬 *Ответ поддержки ({SHOP_NAME}):*\n\n{reply_text}",
            parse_mode="Markdown",
        )
        bot.send_message(message.chat.id, f"✅ Жауап жіберілді -> `{target_id}`", parse_mode="Markdown")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Жіберу қатесі: {e}")


@bot.message_handler(content_types=["text", "photo", "video", "document", "voice", "audio", "sticker"])
def handle_all_messages(message):
    sender_id = message.from_user.id

    if sender_id == ADMIN_ID:
        if message.text and message.text.startswith("/"):
            return

        target_id = extract_target_user_id(message)
        if not target_id:
            bot.send_message(
                message.chat.id,
                "Жауап беру үшін қолданушы хабарламасына **Reply** бас немесе `/reply ID мәтін` деп жаз.",
                parse_mode="Markdown",
            )
            return

        try:
            if message.content_type == "text":
                bot.send_message(
                    target_id,
                    f"💬 *Ответ поддержки ({SHOP_NAME}):*\n\n{message.text}",
                    parse_mode="Markdown",
                )
            elif message.content_type == "photo":
                bot.send_photo(
                    target_id,
                    message.photo[-1].file_id,
                    caption=message.caption or f"💬 Ответ поддержки ({SHOP_NAME})",
                )
            elif message.content_type == "video":
                bot.send_video(
                    target_id,
                    message.video.file_id,
                    caption=message.caption or f"💬 Ответ поддержки ({SHOP_NAME})",
                )
            elif message.content_type == "document":
                bot.send_document(
                    target_id,
                    message.document.file_id,
                    caption=message.caption or f"💬 Ответ поддержки ({SHOP_NAME})",
                )
            elif message.content_type == "voice":
                bot.send_voice(target_id, message.voice.file_id)
            elif message.content_type == "audio":
                bot.send_audio(target_id, message.audio.file_id, caption=message.caption)
            elif message.content_type == "sticker":
                bot.send_sticker(target_id, message.sticker.file_id)

            bot.send_message(message.chat.id, f"✅ Жауап жеткізілді (`{target_id}`)", parse_mode="Markdown")
        except Exception as e:
            bot.send_message(message.chat.id, f"❌ Қате: {e}")
        return

    if message.text and message.text.startswith("/"):
        return

    user_info = get_user_label(message.from_user)
    header = f"📩 *Новый запрос в поддержку*\n👤 {user_info}\n"

    try:
        if message.content_type == "text":
            bot.send_message(
                ADMIN_ID,
                f"{header}\n📝 *Сообщение:*\n{message.text}",
                parse_mode="Markdown",
            )
        elif message.content_type == "photo":
            cap = f"{header}\n🖼 *Фото*" + (f"\n💬 {message.caption}" if message.caption else "")
            bot.send_photo(ADMIN_ID, message.photo[-1].file_id, caption=cap, parse_mode="Markdown")
        elif message.content_type == "video":
            cap = f"{header}\n🎥 *Видео*" + (f"\n💬 {message.caption}" if message.caption else "")
            bot.send_video(ADMIN_ID, message.video.file_id, caption=cap, parse_mode="Markdown")
        elif message.content_type == "document":
            cap = f"{header}\n📎 *Файл*" + (f"\n💬 {message.caption}" if message.caption else "")
            bot.send_document(ADMIN_ID, message.document.file_id, caption=cap, parse_mode="Markdown")
        elif message.content_type == "voice":
            bot.send_message(ADMIN_ID, f"{header}\n🎤 *Голосовое сообщение:*", parse_mode="Markdown")
            bot.send_voice(ADMIN_ID, message.voice.file_id)
        elif message.content_type == "audio":
            bot.send_message(ADMIN_ID, f"{header}\n🎵 *Аудио:*", parse_mode="Markdown")
            bot.send_audio(ADMIN_ID, message.audio.file_id, caption=message.caption)
        elif message.content_type == "sticker":
            bot.send_message(ADMIN_ID, f"{header}\n🎭 *Стикер:*", parse_mode="Markdown")
            bot.send_sticker(ADMIN_ID, message.sticker.file_id)

        bot.send_message(
            message.chat.id,
            "✅ Ваше сообщение отправлено администратору. Ожидайте ответа!",
        )
    except Exception as e:
        print("Forward error:", e)
        bot.send_message(
            message.chat.id,
            "⚠️ Не удалось отправить сообщение. Попробуйте позже.",
        )


if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    bot.infinity_polling(skip_pending=True)
