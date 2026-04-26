from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# ================= TOKEN =================
TOKEN = "8501265572:AAF927SYgV10nzRWlgltlBCd2wHCWk7GOMA"

# ================= DATABASE =================
QUALIFICATION_DB = {
    "physician": {
        "recognized_boards": {
            "arab_board": {
                "keywords": ["arab board"],
                "min_exp_specialist": 3
            },
            "uk_royal": {
                "keywords": ["mrcp", "mrcs", "mrco", "uk"],
                "min_exp_specialist": 3
            },
            "india_pg": {
                "keywords": ["md", "ms", "dnb"],
                "min_exp_specialist": 4
            },
            "pakistan_fcps": {
                "keywords": ["fcps"],
                "min_exp_specialist": 4
            }
        },
        "non_specialist": {
            "keywords": ["mbbs"],
            "min_exp_gp": 2
        }
    }
}

# ================= HELPERS =================
def parse_experience_years(exp_text):
    try:
        exp_text = exp_text.replace(" ", "").replace("–", "-")
        start, end = exp_text.split("-")
        return int(end) - int(start)
    except:
        return 0


def match_qualification(edu, profession):
    edu_lower = edu.lower()
    db = QUALIFICATION_DB.get(profession, {})

    for board, data in db.get("recognized_boards", {}).items():
        for kw in data["keywords"]:
            if kw in edu_lower:
                return {"type": "specialist_track", "board": board, "rules": data}

    for kw in db.get("non_specialist", {}).get("keywords", []):
        if kw in edu_lower:
            return {"type": "gp_track", "rules": db["non_specialist"]}

    return {"type": "unknown", "rules": {}}


# ================= DECISION ENGINE =================
def dhp_decision_engine(data):

    edu = data.get("education", "")
    exp_text = data.get("experience", "")
    lic = data.get("license")
    prac = data.get("practice")
    gap = data.get("gap")
    flow = data.get("flow")

    exp_years = parse_experience_years(exp_text)
    match = match_qualification(edu, flow)

    risk_score = 0
    notes = []

    # License
    if lic in ["lic_no", "lic_exp"]:
        risk_score += 2
        notes.append("No active license")

    # Experience
    if exp_years < 2:
        risk_score += 2
        notes.append("Very low experience")
    elif 2 <= exp_years < 4:
        risk_score += 1
        notes.append("Moderate experience")

    # Practice
    if prac == "prac_no":
        risk_score += 1
        notes.append("Not practicing")

    # Gap
    if gap == "gap_high":
        risk_score += 3
        notes.append("Gap >1 year")
    elif gap == "gap_low":
        risk_score += 1
        notes.append("Minor gap")

    # Risk level
    if risk_score >= 5:
        risk = "High Risk"
    elif risk_score >= 3:
        risk = "Borderline"
    elif risk_score >= 1:
        risk = "Conditionally Eligible"
    else:
        risk = "Likely Eligible"

    pathway = ""
    title = ""

    if flow == "physician":

        if match["type"] == "specialist_track":
            min_exp = match["rules"]["min_exp_specialist"]

            if exp_years >= min_exp and risk_score < 3:
                pathway = "Specialist Pathway"
                title = "Specialist"

            elif exp_years >= 2:
                pathway = "Assistant Specialist / Supervised"
                title = "Assistant Specialist"

            else:
                pathway = "Fallback to GP"
                title = "GP (Supervised)"

        elif match["type"] == "gp_track":
            min_exp = match["rules"]["min_exp_gp"]

            if exp_years >= min_exp and risk_score < 3:
                pathway = "General Practitioner"
                title = "GP"

            elif exp_years >= 1:
                pathway = "GP (Supervised)"
                title = "GP (Supervised)"

            else:
                pathway = "Not Eligible"
                title = "Not Eligible"

        else:
            pathway = "Qualification not recognized clearly"
            title = "Manual Review"
            notes.append("Unknown qualification")

    return {
        "risk": risk,
        "notes": notes,
        "pathway": pathway,
        "title": title,
        "exp_years": exp_years
    }

# ================= START =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("Physician", callback_data='physician')],
        [InlineKeyboardButton("Nurse", callback_data='nurse')],
        [InlineKeyboardButton("Dentist", callback_data='dentist')],
        [InlineKeyboardButton("Pharmacist", callback_data='pharmacy')],
        [InlineKeyboardButton("AHP", callback_data='ahp')],
    ]

    await update.message.reply_text(
        "Qatar Medical Licensing Consultant\n\nSelect your profession:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ================= BUTTON =================
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data in ['physician', 'nurse', 'dentist', 'pharmacy', 'ahp']:
        context.user_data.clear()
        context.user_data['flow'] = data
        context.user_data['step'] = 'education'

        await query.edit_message_text(
            "Enter your qualification:\nExample: India, MD Medicine, 2018"
        )

    elif data == 'next_exp':
        context.user_data['step'] = 'experience'
        await query.edit_message_text("Enter experience (e.g., 2019-2023)")

    elif data in ['lic_yes', 'lic_no', 'lic_exp']:
        context.user_data['license'] = data

        keyboard = [
            [InlineKeyboardButton("Practicing", callback_data='prac_yes')],
            [InlineKeyboardButton("Not Practicing", callback_data='prac_no')],
        ]

        await query.edit_message_text("Practice status:", reply_markup=InlineKeyboardMarkup(keyboard))

    elif data in ['prac_yes', 'prac_no']:
        context.user_data['practice'] = data

        keyboard = [
            [InlineKeyboardButton("No Gap", callback_data='gap_none')],
            [InlineKeyboardButton("<1 Year", callback_data='gap_low')],
            [InlineKeyboardButton(">1 Year", callback_data='gap_high')],
        ]

        await query.edit_message_text("Practice gap:", reply_markup=InlineKeyboardMarkup(keyboard))

    elif data.startswith('gap_'):
        context.user_data['gap'] = data

        result = dhp_decision_engine(context.user_data)

        await query.edit_message_text(
            f"📊 Assessment\n\n"
            f"Qualification: {context.user_data.get('education')}\n"
            f"Experience: {context.user_data.get('experience')} ({result['exp_years']} yrs)\n\n"

            f"Risk: {result['risk']}\n"
            f"Notes: {', '.join(result['notes'])}\n\n"

            f"Pathway: {result['pathway']}\n"
            f"Title: {result['title']}\n\n"

            "⚠️ Final decision depends on DHP/MOPH"
        )

        context.user_data.clear()

# ================= TEXT =================
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    step = context.user_data.get('step')

    if step == 'education':
        context.user_data['education'] = text

        keyboard = [[InlineKeyboardButton("Continue", callback_data='next_exp')]]

        await update.message.reply_text("Saved. Continue:", reply_markup=InlineKeyboardMarkup(keyboard))

    elif step == 'experience':
        context.user_data['experience'] = text

        keyboard = [
            [InlineKeyboardButton("Active License", callback_data='lic_yes')],
            [InlineKeyboardButton("No License", callback_data='lic_no')],
            [InlineKeyboardButton("Expired License", callback_data='lic_exp')],
        ]

        await update.message.reply_text("License status:", reply_markup=InlineKeyboardMarkup(keyboard))

# ================= RUN =================
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

app.run_polling()