import re
import asyncio
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.errors import RPCError

# ────────────────────────────────────────────────
#                  تنظیمات
# ────────────────────────────────────────────────
API_ID = 26602151
API_HASH = "629960a11958bc35748fa5df4fc1cec9"
SESSION_STRING = "1BJWap1wBu2pGfDpCzd-wN-OuZ1gP3NmuOumF82V7OizpShLSpToCzpMVc3AOS8_AEpl7iubnB-yVdE8L2x3vvhbRbv1GpCizdE5URqfiEWMrzN-Fd7x0Mr0qvq38Bzc2ppxVKgtgofEgM8s_RiOe90kswXcR5-69f1c-OfYj6v62hy8IKevqnXia8Q9RHkwFuDnoA0uL6tujGOAdhXyN8zJg_rSnPW30aSSI8o0PcDTEXLu9ZLgT17LmVfi5CXytt6n-EilFtAsg_2rSHY9NdfGtAsOQsHT9sOtshGv6bLazpiS6nshg91XqWNBE1FJkJ-2-ZQbua-UqVz1TLyWPi4tgTchLvjk="
BOT_USERNAME = "@GmailFarmerBot"
TARGET_USER = "@amir_dd_9090M"

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)

# برای جلوگیری از ارسال تکراری اطلاعات اکانت
last_gmail_info = None


async def send_with_retry(entity, message=None, file=None):
    """ارسال با تلاش مجدد"""
    attempt = 0
    while attempt < 5:
        try:
            if message:
                await client.send_message(entity, message)
            elif file:
                await client.send_file(entity, file)
            return True
        except (ConnectionError, RPCError) as e:
            print(f"خطای ارسال (تلاش {attempt+1}): {e}")
            attempt += 1
            await asyncio.sleep(3 + attempt * 2)
        except Exception as e:
            print(f"خطای غیرمنتظره: {e}")
            return False
    print("ارسال ناموفق پس از چند تلاش")
    return False


async def click_button_sequence():
    print("شروع کلیک زنجیره‌ای ...")

    clicked_count = 0
    max_attempts = 8          # سقف برای جلوگیری از گیر کردن
    wait_between = 1.8        # زمان مناسب

    while clicked_count < max_attempts:
        await asyncio.sleep(wait_between)

        try:
            messages = await client.get_messages(BOT_USERNAME, limit=1)
            if not messages:
                print("هیچ پیامی دریافت نشد")
                break

            msg = messages[0]

            if not msg.buttons:
                print("دکمه‌ای وجود ندارد → پایان فرآیند کلیک")
                # ارسال پیام QR فقط وقتی دکمه تمام شد
                qr_text = "🔳 کد QR برنامه Authenticator را ارسال کنید"
                print(f"ارسال پیام به کاربر: {qr_text}")
                await send_with_retry(TARGET_USER, qr_text)
                break

            # کلیک روی اولین دکمه (ردیف 0، ستون 0)
            try:
                await msg.click(0, 0)
                clicked_count += 1
                print(f"کلیک موفق → تعداد: {clicked_count}")
            except Exception as click_err:
                print(f"کلیک ناموفق: {click_err}")
                # اگر کلیک دیگه ممکن نیست → فرض پایان فرآیند
                qr_text = "🔳 کد QR برنامه Authenticator را ارسال کنید"
                await send_with_retry(TARGET_USER, qr_text)
                break

        except Exception as e:
            print(f"خطا در دریافت پیام یا کلیک: {e}")
            await asyncio.sleep(3)

    if clicked_count >= max_attempts:
        print("به حداکثر تعداد کلیک رسید → احتمال مشکل در ربات")


@client.on(events.NewMessage(chats=TARGET_USER))
async def user_handler(event):
    text = (event.raw_text or "").strip()

    if "جیمیل جدید" in text:
        await send_with_retry(BOT_USERNAME, "➕ Register a new account")
        print("درخواست اکانت جدید ارسال شد")

    elif text == "ادامه":
        print("اجرای کلیک زنجیره‌ای ...")
        await click_button_sequence()

    elif text == "کد جدید":
        msgs = await client.get_messages(BOT_USERNAME, limit=1)
        if msgs and msgs[0].buttons:
            await msgs[0].click(0, 0)
            print("درخواست کد جدید ارسال شد")
            await asyncio.sleep(1.3)
            latest = await client.get_messages(BOT_USERNAME, limit=1)
            if latest and latest[0].message:
                await send_with_retry(TARGET_USER, latest[0].message)

    elif event.photo:
        await send_with_retry(BOT_USERNAME, file=event.photo)
        print("تصویر به ربات ارسال شد")

    elif text.isascii() and len(text) > 2:
        await send_with_retry(BOT_USERNAME, text)
        print(f"پیام متنی به ربات: {text[:50]}...")


@client.on(events.NewMessage(chats=BOT_USERNAME))
@client.on(events.MessageEdited(chats=BOT_USERNAME))
async def bot_handler(event):
    global last_gmail_info
    text = (event.raw_text or "").strip()

    if not text:
        return

    # فیلتر پیام‌های ناخواسته / تبلیغاتی
    unwanted = ["Android", "دانلود", "نصب", "Google Play", "APK", "update", "نسخه", "channel", "crypto", "airdrop", "earn"]
    if any(w.lower() in text.lower() for w in unwanted):
        print(f"[فیلتر شد] {text[:70]}...")
        return

    # استخراج اطلاعات جیمیل
    email_match = re.search(r"(?:ایمیل|Email|Gmail):\s*([\w\.-]+@gmail\.com)", text, re.I)
    pass_match  = re.search(r"(?:رمز عبور|Password|Pass|پسورد):\s*([^\n\s]+)", text, re.I)
    name_match  = re.search(r"(?:نام|Name):\s*([^\n]+?)(?=\n|$)", text, re.I)

    if email_match and pass_match:
        name = name_match.group(1).strip() if name_match else "نامشخص"
        email = email_match.group(1).strip()
        password = pass_match.group(1).strip()

        plain = f"👤 Name: {name}\n📧 Email: {email}\n🔑 Password: {password}"
        formatted = f"```\n{plain}\n```"

        if last_gmail_info != formatted:
            last_gmail_info = formatted
            await send_with_retry(TARGET_USER, formatted)
            print(f"اطلاعات اکانت ارسال شد → {email}")
        return

    # ارسال پیام‌های مرتبط فرایند
    if any(kw in text for kw in ["QR", "کد", "تأیید", "موفق", "خطا", "دوباره", "verify", "code", "success", "error"]):
        await send_with_retry(TARGET_USER, text)


async def main():
    print("UserBot شروع به کار کرد...")
    await client.start()
    print("اتصال برقرار شد – منتظر پیام...")
    await client.run_until_disconnected()


if __name__ == "__main__":
    client.loop.run_until_complete(main())