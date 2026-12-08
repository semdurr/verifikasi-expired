# bot.py - Verifikasi Expired
# Bot: @verifikasiexpired_bot
import os
import csv
import threading
from datetime import datetime
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes, ConversationHandler

# Token diambil dari Render, bukan ditulis di sini biar aman
TOKEN = os.getenv("TOKEN")
PORT = int(os.environ.get("PORT", 10000))

LINE, FORMAT, VARIAN, FOTO = range(4)

# === DATA FINAL - EDIT DISINI KALO ADA VARIAN BARU ===
VARIAN_DATA = {
    "LOKAL": ["EM36","EM2","SSAK","SSKA","SSST","SSAB","SSGR","SSAG","SSKC","GR","GK","ST","AB","AJ","KS","KA","ABL","SSL","WC","SM","KSC","KCB","KSS","SP","GR-P5","ST-P5","AB-P5"],
    "EXP MALAYSIA": ["GRM","GKM","STM","ABM","KSCM","KSSM","KCBM"],
    "EXP ARAB": ["GRA","KSCA","KCBA","KSSA"],
    "EXP VIETNAM": ["GRV","KSCV","KCBV"],
    "EXP MADAGASCAR": ["SPGR","SSAB Exp"],
    "EXP MAYOTTE": ["SPGR Mayotte"],
}

def kb_line():
    btns, row = [], []
    for i in range(1, 17):
        row.append(InlineKeyboardButton(f"Line {i}", callback_data=f"line_{i}"))
        if len(row)==4: btns.append(row); row=[]
    if row: btns.append(row)
    return InlineKeyboardMarkup(btns)

def kb_format():
    return InlineKeyboardMarkup([[InlineKeyboardButton(f, callback_data=f"fmt_{f}")] for f in VARIAN_DATA.keys()])

def kb_varian(fmt, page=0):
    varians = VARIAN_DATA[fmt]; per=8; chunk=varians[page*per:(page+1)*per]
    btns, row = [], []
    for v in chunk:
        row.append(InlineKeyboardButton(v, callback_data=f"var_{v}"))
        if len(row)==2: btns.append(row); row=[]
    if row: btns.append(row)
    nav=[]
    if page>0: nav.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"page_{page-1}"))
    if (page+1)*per < len(varians): nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"page_{page+1}"))
    if nav: btns.append(nav)
    return InlineKeyboardMarkup(btns)

async def start(update, context):
    await update.message.reply_text("Halo! Bot Verifikasi Expired.\nKetik /lapor untuk lapor expired.\nKetik /selesai kalau sudah kirim semua foto.")

async def lapor(update, context):
    context.user_data.clear(); context.user_data['foto']=[]
    await update.message.reply_text("Pilih Line Produksi:", reply_markup=kb_line())
    return LINE

async def pilih_line(update, context):
    q=update.callback_query; await q.answer()
    context.user_data['line']=q.data.replace("line_","Line ")
    await q.edit_message_text(f"{context.user_data['line']} dipilih.\nPilih Format:", reply_markup=kb_format())
    return FORMAT

async def pilih_format(update, context):
    q=update.callback_query; await q.answer()
    fmt=q.data.replace("fmt_",""); context.user_data['format']=fmt
    await q.edit_message_text(f"Format: {fmt}\nPilih Varian:", reply_markup=kb_varian(fmt,0))
    return VARIAN

async def pilih_varian_page(update, context):
    q=update.callback_query; await q.answer()
    page=int(q.data.rsplit("_",1)[-1]); fmt=context.user_data['format']
    await q.edit_message_text(f"Format: {fmt}\nPilih Varian:", reply_markup=kb_varian(fmt,page))
    return VARIAN

async def pilih_varian(update, context):
    q=update.callback_query; await q.answer()
    context.user_data['varian']=q.data.replace("var_","")
    await q.edit_message_text(f"✅ Siap!\nLine: {context.user_data['line']}\nFormat: {context.user_data['format']}\nVarian: {context.user_data['varian']}\n\nKirim foto expired-nya sekarang. Bisa banyak sekaligus.\nKalau sudah, ketik /selesai")
    return FOTO

async def terima_foto(update, context):
    context.user_data['foto'].append(update.message.photo[-1].file_id)
    await update.message.reply_text(f"Foto ke-{len(context.user_data['foto'])} diterima. Lanjut kirim lagi, atau /selesai")
    return FOTO

async def selesai(update, context):
    d=context.user_data
    if not d.get('foto'):
        await update.message.reply_text("Belum ada foto. Kirim foto dulu ya."); return FOTO
    now=datetime.now()
    with open('laporan_verifikasi_expired.csv','a',newline='',encoding='utf-8') as f:
        csv.writer(f).writerow([now.strftime("%d-%m-%Y"),now.strftime("%H:%M"),d['line'],d['format'],d['varian'],len(d['foto']),update.effective_user.first_name, f"@{update.effective_user.username}"])
    await update.message.reply_text(f"✅ LAPORAN TERSIMPAN!\n\nLine: {d['line']}\nFormat: {d['format']}\nVarian: {d['varian']}\nJumlah Foto: {len(d['foto'])}\nTanggal: {now.strftime('%d-%m-%Y %H:%M')}\nOleh: @{update.effective_user.username}\n\nKetik /lapor untuk laporan baru.")
    return ConversationHandler.END

async def batal(update, context):
    await update.message.reply_text("Dibatalkan. Ketik /lapor untuk mulai lagi."); return ConversationHandler.END

def run_bot():
    app=Application.builder().token(TOKEN).build()
    conv=ConversationHandler(entry_points=[CommandHandler("lapor",lapor)],states={LINE:[CallbackQueryHandler(pilih_line,pattern="^line_")],FORMAT:[CallbackQueryHandler(pilih_format,pattern="^fmt_")],VARIAN:[CallbackQueryHandler(pilih_varian,pattern="^var_"),CallbackQueryHandler(pilih_varian_page,pattern="^page_")],FOTO:[MessageHandler(filters.PHOTO,terima_foto),CommandHandler("selesai",selesai)]},fallbacks=[CommandHandler("batal",batal)])
    app.add_handler(CommandHandler("start",start)); app.add_handler(conv)
    print("Bot Verifikasi Expired jalan... @verifikasiexpired_bot")
    app.run_polling()

# Biar Render ga bilang error, kita kasih web server kecil
flask_app = Flask(name)
@flask_app.route('/')
def home():
    return "Bot Verifikasi Expired jalan!"

if name == "main":
    threading.Thread(target=run_bot, daemon=True).start()
    flask_app.run(host="0.0.0.0", port=PORT)