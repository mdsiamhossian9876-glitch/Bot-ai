import os
import threading
from flask import Flask
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, CommandHandler, filters
from google import genai

# টোকেনগুলো এনভায়রনমেন্ট থেকে নেয়া হবে (Render ড্যাশবোর্ডে সেট করবেন)
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

# Gemini ক্লায়েন্ট ইনিশিয়ালাইজেশন
client = genai.Client(api_key=GEMINI_API_KEY)

# Flask ওয়েব সার্ভার (Render কে সচল রাখার জন্য)
app_flask = Flask(__name__)

@app_flask.route('/')
def home():
    return "Bot is running perfectly!"

def run_flask():
    app_flask.run(host='0.0.0.0', port=8080)

# টেলিগ্রাম বটের ফাংশন
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_text = "Welcome to Prime Price Action Bot! 📈\n\nUpload your chart screenshot for expert analysis."
    markup = ReplyKeyboardMarkup([[KeyboardButton("Upload Your Chart")]], resize_keyboard=True)
    await update.message.reply_text(welcome_text, reply_markup=markup)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.photo:
        await update.message.reply_text("Scanning chart for VSA, S&R, and Price Action... 🔍")
        file = await update.message.photo[-1].get_file()
        await file.download_to_drive("chart.jpg")
        
        with open("chart.jpg", "rb") as f:
            image_bytes = f.read()
        
        # প্রফেশনাল এবং স্ট্রং প্রম্পট
        prompt = """
        You are an elite, professional Price Action Analyst for Binary and Forex markets.
        Your task is to analyze the provided screenshot and give a high-accuracy trade signal.

        Perform a deep technical analysis covering:
        1. VSA (Volume Spread Analysis): Evaluate buying/selling pressure.
        2. Trend & Structure: Identify major trend (Uptrend/Downtrend/Sideways) and market structure.
        3. Support & Resistance: Pinpoint key S&R zones acting on the current price.
        4. Price Action & Trendlines: Identify breakouts, rejections, or continuation patterns.

        Output your analysis in this format:
        --- MARKET ANALYSIS REPORT ---
        - Trend Direction: [Trend]
        - Market Health: [Strong/Weak/Choppy]
        - Key Levels: [Nearby Support/Resistance]
        - Trade Recommendation: CALL (🟢) OR PUT (🔴)
        - Expected Profit Probability: [%]
        - Detailed Reasoning: [Explain logic using VSA, S&R, and Price Action evidence]
        """
        
        try:
            response = client.models.generate_content(
                model='gemini-3-flash-preview',
                contents=[prompt, {"mime_type": "image/jpeg", "data": image_bytes}]
            )
            await update.message.reply_text(response.text)
        except Exception as e:
            await update.message.reply_text(f"Analysis Error: {str(e)}")

if __name__ == '__main__':
    # Flask সার্ভার আলাদা থ্রেডে চালু করা
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.start()
    
    # টেলিগ্রাম বট চালু করা
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO, handle_message))
    app.run_polling()
