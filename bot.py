import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN")

# START MENU
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("New Medical License", callback_data='new')],
        [InlineKeyboardButton("Physician", callback_data='physician')],
        [InlineKeyboardButton("Dentist", callback_data='dentist')],
        [InlineKeyboardButton("Nurse", callback_data='nurse')],
        [InlineKeyboardButton("Pharmacist", callback_data='pharmacist')],
        [InlineKeyboardButton("Allied Health (AHP)", callback_data='ahp')],
    ]

    await update.message.reply_text(
        "Welcome to Meem Medical Licensing Support.\n\nChoose your category:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# BUTTON HANDLER
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    # PHYSICIAN FLOW
    if query.data == 'physician':
        keyboard = [
            [InlineKeyboardButton("General Practitioner", callback_data='gp')],
            [InlineKeyboardButton("Specialist", callback_data='specialist')],
            [InlineKeyboardButton("Consultant", callback_data='consultant')],
        ]

        await query.edit_message_text(
            "Select your physician category:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # NURSE FLOW
    elif query.data == 'nurse':
        keyboard = [
            [InlineKeyboardButton("Registered General Nurse", callback_data='rgn')],
            [InlineKeyboardButton("LPN", callback_data='lpn')],
            [InlineKeyboardButton("Nurse Technician", callback_data='tech')],
        ]

        await query.edit_message_text(
            "Select your nursing title:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # FINAL RESPONSE (example)
    else:
        await query.edit_message_text(
            "Please send:\n\n1. Education country\n2. Qualification\n3. Graduation year\n\nOur team will review your case."
        )

# MAIN APP
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button))

app.run_polling()
