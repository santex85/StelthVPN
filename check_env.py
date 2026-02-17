"""Check environment variables loading."""
import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

print("=== Environment Variables Check ===")
print()

telegram_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
cryptomus_key = os.getenv("CRYPTOMUS_API_KEY", "")
cryptomus_merchant = os.getenv("CRYPTOMUS_MERCHANT_ID", "")

print(f"TELEGRAM_BOT_TOKEN:")
print(f"  Length: {len(telegram_token)}")
print(f"  First 10 chars: {telegram_token[:10] if telegram_token else 'EMPTY'}...")
print(f"  Looks valid: {'✅' if len(telegram_token) > 40 and ':' in telegram_token else '❌'}")
print()

print(f"CRYPTOMUS_API_KEY:")
print(f"  Length: {len(cryptomus_key)}")
print(f"  First 10 chars: {cryptomus_key[:10] if cryptomus_key else 'EMPTY'}...")
print(f"  Is placeholder: {'⚠️ YES' if 'your_cryptomus' in cryptomus_key.lower() or cryptomus_key == '' else '✅ NO'}")
print()

print(f"CRYPTOMUS_MERCHANT_ID:")
print(f"  Value: {cryptomus_merchant[:20] if cryptomus_merchant else 'EMPTY'}...")
print(f"  Is placeholder: {'⚠️ YES' if 'your_merchant' in cryptomus_merchant.lower() or cryptomus_merchant == '' else '✅ NO'}")
print()

print("=== Recommendations ===")
if len(telegram_token) < 40:
    print("❌ TELEGRAM_BOT_TOKEN is too short or missing")
    print("   Get it from @BotFather on Telegram")
if 'your_cryptomus' in cryptomus_key.lower() or cryptomus_key == '':
    print("❌ CRYPTOMUS_API_KEY is placeholder or missing")
    print("   Get it from Cryptomus dashboard")
if 'your_merchant' in cryptomus_merchant.lower() or cryptomus_merchant == '':
    print("❌ CRYPTOMUS_MERCHANT_ID is placeholder or missing")
    print("   Get it from Cryptomus dashboard")


