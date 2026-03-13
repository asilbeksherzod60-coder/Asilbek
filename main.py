import json
import os
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, PreCheckoutQueryHandler, ContextTypes, MessageHandler, filters
from telegram.constants import ParseMode
from config import BOT_TOKEN, DB_FILE, STAR_PRICES

# Database functions
def load_data():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    return {'users': {}, 'transactions': []}

def save_data(data):
    with open(DB_FILE, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def get_user_data(user_id):
    data = load_data()
    user_id_str = str(user_id)
    if user_id_str not in data['users']:
        data['users'][user_id_str] = {
            'user_id': user_id,
            'stars_balance': 0,
            'created_at': datetime.now().isoformat()
        }
        save_data(data)
    return data['users'][user_id_str]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    get_user_data(user.id)
    
    keyboard = [
        [InlineKeyboardButton("💰 Stars xarid qil", callback_data='buy_stars')],
        [InlineKeyboardButton("💵 Mening balansi", callback_data='balance')],
        [InlineKeyboardButton("ℹ️ Ma'lumot", callback_data='info')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome_text = f"""
👋 Assalomu alaikum, {user.first_name}!

Suz Stars bot-iga xush kelibsiz! 
Bu bot orqali siz Telegram Stars xarid qilishingiz mumkin.

Quyidagi tugmalardan birini tanlang:
"""
    
    await update.message.reply_text(welcome_text, reply_markup=reply_markup)

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    
    if query.data == 'buy_stars':
        keyboard = [
            [InlineKeyboardButton("100 ⭐", callback_data='buy_100')],
            [InlineKeyboardButton("500 ⭐", callback_data='buy_500')],
            [InlineKeyboardButton("1000 ⭐", callback_data='buy_1000')],
            [InlineKeyboardButton("◀️ Orqaga", callback_data='back')],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            text="Qancha star xarid qilishni xoxlaysiz?",
            reply_markup=reply_markup
        )
    
    elif query.data == 'balance':
        user_data = get_user_data(user_id)
        balance_text = f"💵 Sizning balans: {user_data['stars_balance']} ⭐"
        
        keyboard = [[InlineKeyboardButton("◀️ Orqaga", callback_data='back')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(text=balance_text, reply_markup=reply_markup)
    
    elif query.data == 'info':
        info_text = """
ℹ️ **Bot haqida:**

Bu bot Telegram Stars orqali to'lovlarni qabul qiladi.

**Xususiyatlari:**
✅ Xavfsiz to'lov tizimi
✅ Tezkor to'lov muammolari hal qilish
✅ Balans ko'rish
✅ Reklama yo'q

**Qanday ishlaydi:**
1. "💰 Stars xarid qil" tugmasini bosing
2. Miqdorni tanlang
3. To'lovni tasdiqlab qiling
4. Stars balansiga qo'shiladi!

Agar muammo bo'lsa, @BotFather bilan bog'laning.
"""
        keyboard = [[InlineKeyboardButton("◀️ Orqaga", callback_data='back')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text=info_text,
            reply_markup=reply_markup,
            parse_mode=ParseMode.MARKDOWN
        )
    
    elif query.data == 'back':
        keyboard = [
            [InlineKeyboardButton("💰 Stars xarid qil", callback_data='buy_stars')],
            [InlineKeyboardButton("💵 Mening balansi", callback_data='balance')],
            [InlineKeyboardButton("ℹ️ Ma'lumot", callback_data='info')],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            text="👉 Quyidagi tugmalardan birini tanlang:",
            reply_markup=reply_markup
        )
    
    elif query.data in ['buy_100', 'buy_500', 'buy_1000']:
        # Handle star purchases
        amount_map = {'buy_100': 100, 'buy_500': 500, 'buy_1000': 1000}
        stars_amount = amount_map[query.data]
        
        # Create invoice
        await context.bot.send_invoice(
            chat_id=user_id,
            title=f"{stars_amount} ⭐ Telegram Stars",
            description=f"{stars_amount} Telegram Stars xarid qiling",
            payload=f"stars_{stars_amount}_{user_id}_{datetime.now().timestamp()}",
            provider_token="",  # XEC (Telegram Stars) doesn't need provider token
            currency="XEC",
            prices=[{"label": f"{stars_amount} Stars", "amount": stars_amount}],
            start_parameter=f"buy_{stars_amount}"
        )

async def pre_checkout_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Answer the PreCheckoutQuery"""
    query = update.pre_checkout_query
    
    # Check if the payload is valid
    if query.invoice_payload.startswith('stars_'):
        await query.answer(ok=True)
    else:
        await query.answer(ok=False, error_message="Xatolik yuz berdi. Qayta urinib ko'ring.")

async def successful_payment_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Successful payment handler"""
    payment = update.message.successful_payment
    user_id = update.effective_user.id
    
    # Extract stars amount from payload
    payload_parts = payment.invoice_payload.split('_')
    stars_amount = int(payload_parts[1])
    
    # Update user balance
    data = load_data()
    user_id_str = str(user_id)
    if user_id_str in data['users']:
        data['users'][user_id_str]['stars_balance'] += stars_amount
    
    # Record transaction
    data['transactions'].append({
        'user_id': user_id,
        'amount': stars_amount,
        'timestamp': datetime.now().isoformat(),
        'payment_id': payment.telegram_payment_charge_id
    })
    
    save_data(data)
    
    # Send confirmation
    success_text = f"""
✅ **To'lov muvaffaqiyatli!**

+{stars_amount} ⭐ sizning balansingizga qo'shildi.

🎉 Rahmat xarid qilganingiz uchun!
"""
    
    keyboard = [
        [InlineKeyboardButton("💰 Yana xarid qil", callback_data='buy_stars')],
        [InlineKeyboardButton("💵 Balansi ko'rish", callback_data='balance')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(success_text, reply_markup=reply_markup, parse_mode=ParseMode.MARKDOWN)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
📖 **Yordam menyu:**

/start - Botni qayta ishga tushirish
/help - Bu ko'rsatma
/balance - Sizning balans

**Stars xarid qilish:**
/buy - xarid menusiga o'tish

Agar savollaringiz bo'lsa, @BotFather bilan bog'laning.
"""
    await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)

def main():
    # Create the Application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(PreCheckoutQueryHandler(pre_checkout_callback))
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment_callback))
    
    # Start the bot
    print("🤖 Bot ishga tushdi! ✅")
    print("=" * 50)
    print("Telegramda botni qidiring: @SuzStarsBot")
    print("yoki /start ni bosing")
    print("=" * 50)
    
    application.run_polling()

if __name__ == '__main__':
    main()

