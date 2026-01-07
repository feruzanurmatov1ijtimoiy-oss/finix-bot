import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
import base64
from datetime import datetime
import random
import json

# =============== SOZLAMALAR ===============
BOT_TOKEN = "8433210268:AAFKbTz2mOlcF4vezlIt13p9VPc6SDK30tY"
ADMIN_ID = 8464877316  # Admin ID
SECRET_PASSWORD = "FINIX BOT ADMIN"
VIP_USERS = {8405747390}
  # VIP userlar ID lari
# ==========================================

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Global ma'lumotlar
users_db = {}  # {user_id: {'name': '', 'status': '', 'partner': None, 'messages': []}}
active_chats = {}  # {user_id: partner_id}
waiting_users = []  # Random chat kutayotganlar
all_messages = []  # Barcha xabarlar (admin uchun)
banned_users = set()
admin_monitoring = {}  # {admin_id: {'monitoring': user_id}}

# Shifrlash funksiyalari
def encrypt(msg: str, key: str) -> str:
    k = key.encode()
    m = msg.encode()
    enc = bytearray()
    for i, b in enumerate(m):
        enc.append(b ^ k[i % len(k)])
    return base64.b64encode(enc).decode()

def decrypt(enc: str, key: str) -> str:
    try:
        k = key.encode()
        eb = base64.b64decode(enc.encode())
        dec = bytearray()
        for i, b in enumerate(eb):
            dec.append(b ^ k[i % len(k)])
        return dec.decode()
    except:
        return "❌ Xato"

# Caesar cipher
def caesar_encrypt(text: str, shift: int = 3) -> str:
    result = ""
    for char in text:
        if char.isalpha():
            ascii_offset = 65 if char.isupper() else 97
            result += chr((ord(char) - ascii_offset + shift) % 26 + ascii_offset)
        else:
            result += char
    return result

def caesar_decrypt(text: str, shift: int = 3) -> str:
    return caesar_encrypt(text, -shift)

# Reverse text
def reverse_text(text: str) -> str:
    return text[::-1]

# Base64 encoding
def base64_encode(text: str) -> str:
    return base64.b64encode(text.encode()).decode()

def base64_decode(text: str) -> str:
    try:
        return base64.b64decode(text.encode()).decode()
    except:
        return "❌ Xato"

# User tekshirish
def is_admin(uid: int) -> bool:
    return uid == ADMIN_ID

def is_vip(uid: int) -> bool:
    return uid in VIP_USERS or is_admin(uid)

def is_banned(uid: int) -> bool:
    return uid in banned_users

def get_user(uid: int):
    if uid not in users_db:
        users_db[uid] = {
            'name': '',
            'status': 'free',
            'partner': None,
            'messages': [],
            'join_date': datetime.now(),
            'total_chats': 0,
            'sent_messages': 0
        }
    return users_db[uid]

# /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid = user.id
    
    if is_banned(uid):
        await update.message.reply_text("🚫 Siz bandan oldingiz!")
        return
    
    get_user(uid)
    users_db[uid]['name'] = user.first_name
    
    if is_admin(uid):
        keyboard = [
            [InlineKeyboardButton("🎛 Admin Panel", callback_data='admin_panel')],
            [InlineKeyboardButton("💬 Chat", callback_data='chat_menu')],
            [InlineKeyboardButton("🔐 Secret PRO", callback_data='secret_menu')],
            [InlineKeyboardButton("👁️ Live Monitor", callback_data='live_monitor')]
        ]
    elif is_vip(uid):
        keyboard = [
            [InlineKeyboardButton("💬 Chat", callback_data='chat_menu')],
            [InlineKeyboardButton("🔐 Secret PRO", callback_data='secret_menu')],
            [InlineKeyboardButton("⚙️ Profil", callback_data='profile')]
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("💬 Chat Boshlash", callback_data='chat_menu')],
            [InlineKeyboardButton("⚙️ Profil", callback_data='profile')],
            [InlineKeyboardButton("ℹ️ Yordam", callback_data='help')]
        ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    role = "👑 Admin" if is_admin(uid) else "⭐ VIP" if is_vip(uid) else "👤 User"
    
    await update.message.reply_text(
        f"🔥 *FINIX BOT PRO MAX*\n\n"
        f"👋 Salom, {user.first_name}!\n"
        f"{role}\n"
        f"🆔 ID: `{uid}`\n\n"
        f"📱 Menyudan tanlang:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

# Button handler
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid = query.from_user.id
    await query.answer()
    
    if is_banned(uid):
        await query.edit_message_text("🚫 Ban!")
        return
    
    # ==================== ADMIN PANEL ====================
    if query.data == 'admin_panel':
        if not is_admin(uid):
            await query.edit_message_text("⛔ Faqat admin!")
            return
        
        online = len([u for u in users_db if users_db[u]['status'] != 'offline'])
        active = len(active_chats) // 2
        
        keyboard = [
            [InlineKeyboardButton(f"👥 Online: {online}", callback_data='view_online_detail')],
            [InlineKeyboardButton(f"💬 Chatlar: {active}", callback_data='view_active_chats')],
            [InlineKeyboardButton("📊 Statistika", callback_data='admin_stats')],
            [InlineKeyboardButton("🚫 Ban/Unban", callback_data='ban_menu')],
            [InlineKeyboardButton("⭐ VIP boshqarish", callback_data='vip_menu')],
            [InlineKeyboardButton("👁️ Chat Monitoring", callback_data='live_monitor')],
            [InlineKeyboardButton("📜 Xabar Tarixi", callback_data='message_history')],
            [InlineKeyboardButton("🔙 Orqaga", callback_data='back_main')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "🎛 *ADMIN PANEL PRO MAX*\n\n"
            f"👥 Online: {online}\n"
            f"💬 Faol chatlar: {active}\n"
            f"📝 Jami userlar: {len(users_db)}\n"
            f"🚫 Banlangan: {len(banned_users)}\n"
            f"⭐ VIP: {len(VIP_USERS)}\n"
            f"📨 Jami xabarlar: {len(all_messages)}",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    # Online userlar batafsil
    elif query.data == 'view_online_detail':
        if not is_admin(uid):
            return
        
        online_list = []
        for u in users_db:
            user_data = users_db[u]
            if user_data['status'] != 'offline':
                status_emoji = "💬" if user_data['status'] == 'chatting' else "⏳" if user_data['status'] == 'waiting' else "🟢"
                partner_info = f" → {users_db[user_data['partner']]['name']}" if user_data['partner'] else ""
                online_list.append(
                    f"{status_emoji} {user_data['name']} (`{u}`){partner_info}\n"
                    f"   Status: {user_data['status']}"
                )
        
        text = "👥 *ONLINE USERLAR (Batafsil)*\n\n" + "\n\n".join(online_list[:20] or ["Hech kim yo'q"])
        
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data='admin_panel')]]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    
    # Faol chatlar batafsil
    elif query.data == 'view_active_chats':
        if not is_admin(uid):
            return
        
        chats_list = []
        seen = set()
        for u1, u2 in active_chats.items():
            if u1 not in seen:
                u1_data = users_db[u1]
                u2_data = users_db[u2]
                msg_count = len([m for m in all_messages if (m['from'] == u1 and m['to'] == u2) or (m['from'] == u2 and m['to'] == u1)])
                
                chats_list.append(
                    f"💬 {u1_data['name']} (`{u1}`) ↔️ {u2_data['name']} (`{u2}`)\n"
                    f"   📨 Xabarlar: {msg_count}"
                )
                seen.add(u1)
                seen.add(u2)
        
        text = "💬 *FAOL CHATLAR*\n\n" + "\n\n".join(chats_list[:15] or ["Hech kim yo'q"])
        
        keyboard = [
            [InlineKeyboardButton("👁️ Chat Monitoring", callback_data='live_monitor')],
            [InlineKeyboardButton("🔙 Orqaga", callback_data='admin_panel')]
        ]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    
    # Live Chat Monitoring
    elif query.data == 'live_monitor':
        if not is_admin(uid):
            return
        
        chats_list = []
        seen = set()
        chat_buttons = []
        
        for u1, u2 in active_chats.items():
            if u1 not in seen:
                u1_data = users_db[u1]
                u2_data = users_db[u2]
                chats_list.append(f"💬 {u1_data['name']} ↔️ {u2_data['name']}")
                chat_buttons.append([InlineKeyboardButton(
                    f"👁️ {u1_data['name']} ↔️ {u2_data['name']}", 
                    callback_data=f'monitor_{u1}'
                )])
                seen.add(u1)
                seen.add(u2)
        
        text = "👁️ *LIVE CHAT MONITORING*\n\n"
        if chats_list:
            text += "Chatni tanlang:\n\n" + "\n".join(chats_list[:10])
        else:
            text += "Hozir faol chatlar yo'q"
        
        chat_buttons.append([InlineKeyboardButton("🔙 Orqaga", callback_data='admin_panel')])
        
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(chat_buttons), parse_mode='Markdown')
    
    # Monitor specific chat
    elif query.data.startswith('monitor_'):
        if not is_admin(uid):
            return
        
        target_id = int(query.data.split('_')[1])
        partner_id = active_chats.get(target_id)
        
        if not partner_id:
            await query.answer("❌ Chat tugagan!", show_alert=True)
            return
        
        # Get last 10 messages
        chat_messages = [m for m in all_messages if 
                        (m['from'] == target_id and m['to'] == partner_id) or 
                        (m['from'] == partner_id and m['to'] == target_id)][-10:]
        
        text = f"👁️ *CHAT MONITORING*\n\n"
        text += f"👤 {users_db[target_id]['name']} ↔️ {users_db[partner_id]['name']}\n\n"
        text += "📜 *So'nggi 10 ta xabar:*\n\n"
        
        for msg in chat_messages:
            sender = users_db[msg['from']]['name']
            time = msg['time'].strftime('%H:%M:%S')
            text += f"[{time}] {sender}: {msg['text'][:50]}...\n"
        
        if not chat_messages:
            text += "Hali xabar yo'q"
        
        keyboard = [
            [InlineKeyboardButton("🔄 Yangilash", callback_data=f'monitor_{target_id}')],
            [InlineKeyboardButton("📜 To'liq Tarix", callback_data=f'full_history_{target_id}_{partner_id}')],
            [InlineKeyboardButton("🔙 Orqaga", callback_data='live_monitor')]
        ]
        
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    
    # Full chat history
    elif query.data.startswith('full_history_'):
        if not is_admin(uid):
            return
        
        parts = query.data.split('_')
        u1 = int(parts[2])
        u2 = int(parts[3])
        
        chat_messages = [m for m in all_messages if 
                        (m['from'] == u1 and m['to'] == u2) or 
                        (m['from'] == u2 and m['to'] == u1)]
        
        text = f"📜 *TO'LIQ CHAT TARIXI*\n\n"
        text += f"👤 {users_db[u1]['name']} ↔️ {users_db[u2]['name']}\n"
        text += f"📨 Jami: {len(chat_messages)} xabar\n\n"
        
        for msg in chat_messages[-30:]:
            sender = users_db[msg['from']]['name']
            time = msg['time'].strftime('%d.%m %H:%M')
            text += f"[{time}] *{sender}:*\n{msg['text']}\n\n"
        
        if not chat_messages:
            text += "Xabarlar yo'q"
        
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data=f'monitor_{u1}')]]
        
        # Split into multiple messages if too long
        if len(text) > 4000:
            chunks = [text[i:i+4000] for i in range(0, len(text), 4000)]
            for chunk in chunks[:-1]:
                await context.bot.send_message(uid, chunk, parse_mode='Markdown')
            await query.edit_message_text(chunks[-1], reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
        else:
            await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    
    # Message History
    elif query.data == 'message_history':
        if not is_admin(uid):
            return
        
        recent = all_messages[-20:]
        text = "📜 *XABAR TARIXI* (So'nggi 20 ta)\n\n"
        
        for msg in recent:
            sender = users_db[msg['from']]['name']
            receiver = users_db[msg['to']]['name']
            time = msg['time'].strftime('%d.%m %H:%M')
            text += f"[{time}] {sender} → {receiver}\n💬 {msg['text'][:40]}...\n\n"
        
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data='admin_panel')]]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
    
    # ==================== SECRET MENU PRO MAX ====================
    elif query.data == 'secret_menu':
        if not is_vip(uid):
            await query.edit_message_text("🔒 Bu funksiya VIP uchun!")
            return
        
        keyboard = [
            [InlineKeyboardButton("🔐 XOR Shifrlash", callback_data='secret_xor')],
            [InlineKeyboardButton("🔑 Caesar Cipher", callback_data='secret_caesar')],
            [InlineKeyboardButton("🔄 Reverse Text", callback_data='secret_reverse')],
            [InlineKeyboardButton("📦 Base64", callback_data='secret_base64')],
            [InlineKeyboardButton("🎭 Morse Code", callback_data='secret_morse')],
            [InlineKeyboardButton("👻 Anonim Xabar", callback_data='anon_message')],
            [InlineKeyboardButton("🔥 Text Art", callback_data='text_art')],
            [InlineKeyboardButton("🔙 Orqaga", callback_data='back_main')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "🔐 *SECRET PANEL PRO MAX*\n\n"
            "⭐ VIP Funksiyalar:\n\n"
            "🔐 XOR Shifrlash - Maxfiy kalit bilan\n"
            "🔑 Caesar Cipher - Klassik shifrlash\n"
            "🔄 Reverse Text - Teskari matn\n"
            "📦 Base64 - Kodlash/dekodlash\n"
            "🎭 Morse Code - Morze kodiga aylantirish\n"
            "👻 Anonim - Noma'lum xabar yuborish\n"
            "🔥 Text Art - ASCII san'at",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    # XOR Encryption
    elif query.data == 'secret_xor':
        if not is_vip(uid):
            return
        
        context.user_data['secret_mode'] = 'xor_key'
        await query.edit_message_text(
            "🔐 *XOR SHIFRLASH*\n\n"
            "Maxfiy kalitni kiriting (parol):",
            parse_mode='Markdown'
        )
    
    # Caesar Cipher
    elif query.data == 'secret_caesar':
        if not is_vip(uid):
            return
        
        keyboard = [
            [InlineKeyboardButton("🔐 Shifrlash", callback_data='caesar_encrypt')],
            [InlineKeyboardButton("🔓 Deshifrlash", callback_data='caesar_decrypt')],
            [InlineKeyboardButton("🔙 Orqaga", callback_data='secret_menu')]
        ]
        
        await query.edit_message_text(
            "🔑 *CAESAR CIPHER*\n\n"
            "Klassik shifrlash usuli\n"
            "Harflarni 3 ta oldinga suradi\n\n"
            "Tanlang:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    elif query.data == 'caesar_encrypt':
        context.user_data['secret_mode'] = 'caesar_enc'
        await query.edit_message_text("🔐 Shifrlanadigan matnni yozing:")
    
    elif query.data == 'caesar_decrypt':
        context.user_data['secret_mode'] = 'caesar_dec'
        await query.edit_message_text("🔓 Deshifrlanadigan matnni yozing:")
    
    # Reverse Text
    elif query.data == 'secret_reverse':
        if not is_vip(uid):
            return
        
        context.user_data['secret_mode'] = 'reverse'
        await query.edit_message_text(
            "🔄 *REVERSE TEXT*\n\n"
            "Matnni teskari aylantirish\n\n"
            "Matnni kiriting:",
            parse_mode='Markdown'
        )
    
    # Base64
    elif query.data == 'secret_base64':
        if not is_vip(uid):
            return
        
        keyboard = [
            [InlineKeyboardButton("📦 Kodlash", callback_data='base64_encode')],
            [InlineKeyboardButton("📤 Dekodlash", callback_data='base64_decode')],
            [InlineKeyboardButton("🔙 Orqaga", callback_data='secret_menu')]
        ]
        
        await query.edit_message_text(
            "📦 *BASE64*\n\n"
            "Matnni Base64 formatiga aylantirish\n\n"
            "Tanlang:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    elif query.data == 'base64_encode':
        context.user_data['secret_mode'] = 'b64_enc'
        await query.edit_message_text("📦 Kodlanadigan matnni yozing:")
    
    elif query.data == 'base64_decode':
        context.user_data['secret_mode'] = 'b64_dec'
        await query.edit_message_text("📤 Dekodlanadigan Base64 matnni yozing:")
    
    # Chat Menu
    elif query.data == 'chat_menu':
        user = get_user(uid)
        
        if user['status'] == 'chatting':
            keyboard = [
                [InlineKeyboardButton("❌ Chatni tugatish", callback_data='end_chat')],
                [InlineKeyboardButton("🔙 Orqaga", callback_data='back_main')]
            ]
        else:
            keyboard = [
                [InlineKeyboardButton("🎲 Random chat", callback_data='random_chat')],
                [InlineKeyboardButton("👥 Online userlar", callback_data='online_users')],
                [InlineKeyboardButton("🔙 Orqaga", callback_data='back_main')]
            ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "💬 *CHAT MENYU*\n\n"
            f"Holat: {user['status']}\n"
            f"Chatlar: {user['total_chats']}\n"
            f"Xabarlar: {user['sent_messages']}\n\n"
            "Tanlang:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    # Random chat
    elif query.data == 'random_chat':
        user = get_user(uid)
        
        if user['status'] == 'chatting':
            await query.edit_message_text("❌ Siz allaqachon chatdasiz!")
            return
        
        # Kutayotganlar bormi?
        available = [u for u in waiting_users if u != uid]
        
        if available:
            partner_id = random.choice(available)
            waiting_users.remove(partner_id)
            
            # Chatni boshlash
            active_chats[uid] = partner_id
            active_chats[partner_id] = uid
            users_db[uid]['status'] = 'chatting'
            users_db[uid]['partner'] = partner_id
            users_db[uid]['total_chats'] += 1
            users_db[partner_id]['status'] = 'chatting'
            users_db[partner_id]['partner'] = uid
            users_db[partner_id]['total_chats'] += 1
            
            await query.edit_message_text(
                "✅ *Sherik topildi!*\n\n"
                "💬 Xabar yozing, sherigingizga yuboriladi.\n"
                "❌ Tugatish: /end",
                parse_mode='Markdown'
            )
            
            await context.bot.send_message(
                partner_id,
                "✅ *Sherik topildi!*\n\n"
                "💬 Xabar yozing!\n"
                "❌ Tugatish: /end",
                parse_mode='Markdown'
            )
        else:
            waiting_users.append(uid)
            user['status'] = 'waiting'
            
            await query.edit_message_text(
                "⏳ *Sherik kutilmoqda...*\n\n"
                "Biror kishi qo'shilguncha kuting.\n"
                "❌ Bekor qilish: /cancel",
                parse_mode='Markdown'
            )
    
    # Admin stats
    elif query.data == 'admin_stats':
        if not is_admin(uid):
            return
        
        total_msgs = len(all_messages)
        active_now = len([u for u in users_db if users_db[u]['status'] == 'chatting'])
        
        await query.edit_message_text(
            "📊 *STATISTIKA PRO*\n\n"
            f"👥 Jami userlar: {len(users_db)}\n"
            f"💬 Jami xabarlar: {total_msgs}\n"
            f"🚫 Banlangan: {len(banned_users)}\n"
            f"⭐ VIP: {len(VIP_USERS)}\n"
            f"🔥 Hozir chatda: {active_now}\n"
            f"⏳ Kutayotganlar: {len(waiting_users)}",
            parse_mode='Markdown'
        )
    
    # Profile
    elif query.data == 'profile':
        user = get_user(uid)
        role = "👑 Admin" if is_admin(uid) else "⭐ VIP" if is_vip(uid) else "👤 User"
        
        await query.edit_message_text(
            f"👤 *PROFIL*\n\n"
            f"Ism: {user['name']}\n"
            f"ID: `{uid}`\n"
            f"Rol: {role}\n"
            f"Holat: {user['status']}\n"
            f"💬 Chatlar: {user['total_chats']}\n"
            f"📨 Xabarlar: {user['sent_messages']}\n"
            f"Qo'shilgan: {user['join_date'].strftime('%Y-%m-%d')}",
            parse_mode='Markdown'
        )
    
    # Help
    elif query.data == 'help':
        await query.edit_message_text(
            "📖 *YORDAM*\n\n"
            "*Buyruqlar:*\n"
            "/start - Boshlash\n"
            "/end - Chatni tugatish\n"
            "/cancel - Kutishni bekor qilish\n\n"
            "💬 Chatda bo'lganingizda xabar yozing!",
            parse_mode='Markdown'
        )
    
    # Back to main
    elif query.data == 'back_main':
        # Recreate start message
        user = update.effective_user
        uid = user.id
        
        if is_admin(uid):
            keyboard = [
                [InlineKeyboardButton("🎛 Admin Panel", callback_data='admin_panel')],
                [InlineKeyboardButton("💬 Chat", callback_data='chat_menu')],
                [InlineKeyboardButton("🔐 Secret PRO", callback_data='secret_menu')],
                [InlineKeyboardButton("👁️ Live Monitor", callback_data='live_monitor')]
            ]
        elif is_vip(uid):
            keyboard = [
                [InlineKeyboardButton("💬 Chat", callback_data='chat_menu')],
                [InlineKeyboardButton("🔐 Secret PRO", callback_data='secret_menu')],
                [InlineKeyboardButton("⚙️ Profil", callback_data='profile')]
            ]
        else:
            keyboard = [
                [InlineKeyboardButton("💬 Chat Boshlash", callback_data='chat_menu')],
                [InlineKeyboardButton("⚙️ Profil", callback_data='profile')],
                [InlineKeyboardButton("ℹ️ Yordam", callback_data='help')]
            ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        role = "👑 Admin" if is_admin(uid) else "⭐ VIP" if is_vip(uid) else "👤 User"
        
        await query.edit_message_text(
            f"🔥 *FINIX BOT PRO MAX*\n\n"
            f"👋 Salom, {user.first_name}!\n"
            f"{role}\n"
            f"🆔 ID: `{uid}`\n\n"
            f"📱 Menyudan tanlang:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

# Xabar yuborish
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text
    
    if is_banned(uid):
        return
    
    user = get_user(uid)
    
    # Secret mode tekshirish
    if 'secret_mode' in context.user_data:
        mode = context.user_data['secret_mode']
        
        if mode == 'xor_key':
            context.user_data['xor_key'] = text
            context.user_data['secret_mode'] = 'xor_text'
            await update.message.reply_text("✅ Kalit saqlandi!\n\nEndi shifrlanadigan matnni yozing:")
            return
        
        elif mode == 'xor_text':
            key = context.user_data.get('xor_key', 'default')
            encrypted = encrypt(text, key)
            await update.message.reply_text(
                f"🔐 *Shifrlangan:*\n`{encrypted}`\n\n"
                f"🔓 Deshifrlash uchun xuddi shu kalitni ishlating!",
                parse_mode='Markdown'
            )
            del context.user_data['secret_mode']
            del context.user_data['xor_key']
            return
        
        elif mode == 'caesar_enc':
            encrypted = caesar_encrypt(text)
            await update.message.reply_text(
                f"🔐 *Caesar Shifrlangan:*\n`{encrypted}`\n\n"
                f"🔓 Shift: 3",
                parse_mode='Markdown'
            )
            del context.user_data['secret_mode']
            return
        
        elif mode == 'caesar_dec':
            decrypted = caesar_decrypt(text)
            await update.message.reply_text(
                f"🔓 *Deshifrlangan:*\n`{decrypted}`",
                parse_mode='Markdown'
            )
            del context.user_data['secret_mode']
            return
        
        elif mode == 'reverse':
            reversed_text = reverse_text(text)
            await update.message.reply_text(
                f"🔄 *Teskari matn:*\n`{reversed_text}`",
                parse_mode='Markdown'
            )
            del context.user_data['secret_mode']
            return
        
        elif mode == 'b64_enc':
            encoded = base64_encode(text)
            await update.message.reply_text(
                f"📦 *Base64 kodlangan:*\n`{encoded}`",
                parse_mode='Markdown'
            )
            del context.user_data['secret_mode']
            return
        
        elif mode == 'b64_dec':
            decoded = base64_decode(text)
            await update.message.reply_text(
                f"📤 *Dekodlangan:*\n`{decoded}`",
                parse_mode='Markdown'
            )
            del context.user_data['secret_mode']
            return
    
    # Chat holatida
    if user['status'] == 'chatting' and user['partner']:
        partner_id = user['partner']
        
        # Xabarni saqlash
        msg_data = {
            'from': uid,
            'to': partner_id,
            'text': text,
            'time': datetime.now()
        }
        all_messages.append(msg_data)
        users_db[uid]['messages'].append(msg_data)
        users_db[uid]['sent_messages'] += 1
        
        # Sherikga yuborish
        await context.bot.send_message(
            partner_id,
            f"💬 *Sherik:* {text}",
            parse_mode='Markdown'
        )
        
        # Admin monitoring
        if ADMIN_ID in active_chats or True:  # Admin har doim kuzatib turadi
            try:
                await context.bot.send_message(
                    ADMIN_ID,
                    f"👁️ *LIVE MONITOR*\n\n"
                    f"👤 {users_db[uid]['name']} → {users_db[partner_id]['name']}\n"
                    f"💬 {text}",
                    parse_mode='Markdown'
                )
            except:
                pass
        
        await update.message.reply_text("✅ Yuborildi!")

# /end - chatni tugatish
async def end_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user = get_user(uid)
    
    if user['status'] != 'chatting':
        await update.message.reply_text("❌ Siz chatda emassiz!")
        return
    
    partner_id = user['partner']
    
    # Chatni tugatish
    if partner_id:
        users_db[partner_id]['status'] = 'free'
        users_db[partner_id]['partner'] = None
        active_chats.pop(partner_id, None)
        
        await context.bot.send_message(partner_id, "❌ Sherik chatni tugatdi!")
    
    user['status'] = 'free'
    user['partner'] = None
    active_chats.pop(uid, None)
    
    await update.message.reply_text("✅ Chat tugatildi! /start")

# /cancel - kutishni bekor qilish
async def cancel_wait(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    
    if uid in waiting_users:
        waiting_users.remove(uid)
        users_db[uid]['status'] = 'free'
        await update.message.reply_text("✅ Bekor qilindi! /start")
    else:
        await update.message.reply_text("❌ Siz kutishmiyapsiz!")

# /ban - user ban qilish (admin)
async def ban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    
    if not context.args:
        await update.message.reply_text("Foydalanish: /ban <user_id>")
        return
    
    target = int(context.args[0])
    banned_users.add(target)
    
    # Agar chatda bo'lsa tugatish
    if target in active_chats:
        partner = active_chats[target]
        active_chats.pop(target, None)
        active_chats.pop(partner, None)
        users_db[target]['status'] = 'free'
        users_db[target]['partner'] = None
        users_db[partner]['status'] = 'free'
        users_db[partner]['partner'] = None
    
    await update.message.reply_text(f"✅ User {target} banlandi!")

# /unban
async def unban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    
    if not context.args:
        await update.message.reply_text("Foydalanish: /unban <user_id>")
        return
    
    target = int(context.args[0])
    banned_users.discard(target)
    
    await update.message.reply_text(f"✅ User {target} unban qilindi!")

# /addvip
async def add_vip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    
    if not context.args:
        await update.message.reply_text("Foydalanish: /addvip <user_id>")
        return
    
    target = int(context.args[0])
    VIP_USERS.add(target)
    
    await update.message.reply_text(f"✅ User {target} VIP qilindi!")
    
    # Userga xabar
    try:
        await context.bot.send_message(
            target,
            "🎉 *Tabriklaymiz!*\n\n"
            "Siz VIP foydalanuvchiga aylandingiz!\n"
            "🔐 Secret funksiyalar ochildi!",
            parse_mode='Markdown'
        )
    except:
        pass

# /removevip
async def remove_vip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    
    if not context.args:
        await update.message.reply_text("Foydalanish: /removevip <user_id>")
        return
    
    target = int(context.args[0])
    VIP_USERS.discard(target)
    
    await update.message.reply_text(f"✅ User {target} VIP dan olindi!")

# /broadcast - hammaga xabar (admin)
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    
    if not context.args:
        await update.message.reply_text("Foydalanish: /broadcast <xabar>")
        return
    
    message = ' '.join(context.args)
    sent = 0
    
    for user_id in users_db:
        try:
            await context.bot.send_message(
                user_id,
                f"📢 *ADMIN XABARI*\n\n{message}",
                parse_mode='Markdown'
            )
            sent += 1
        except:
            pass
    
    await update.message.reply_text(f"✅ {sent} ta userga yuborildi!")

# /stats - tezkor statistika (admin)
async def quick_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    
    online = len([u for u in users_db if users_db[u]['status'] != 'offline'])
    chatting = len([u for u in users_db if users_db[u]['status'] == 'chatting'])
    
    await update.message.reply_text(
        f"📊 *TEZKOR STATISTIKA*\n\n"
        f"👥 Jami: {len(users_db)}\n"
        f"🟢 Online: {online}\n"
        f"💬 Chatda: {chatting}\n"
        f"⏳ Kutmoqda: {len(waiting_users)}\n"
        f"📨 Xabarlar: {len(all_messages)}",
        parse_mode='Markdown'
    )

# Error handler
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Error: {context.error}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("end", end_chat))
    app.add_handler(CommandHandler("cancel", cancel_wait))
    app.add_handler(CommandHandler("ban", ban_user))
    app.add_handler(CommandHandler("unban", unban_user))
    app.add_handler(CommandHandler("addvip", add_vip))
    app.add_handler(CommandHandler("removevip", remove_vip))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("stats", quick_stats))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)
    
    logger.info("🔥 FINIX BOT PRO MAX ishga tushdi!")
    print("="*50)
    print("🔥 FINIX CHAT BOT PRO MAX")
    print(f"👑 Admin: {ADMIN_ID}")
    print(f"⭐ VIP: {len(VIP_USERS)} ta")
    print("="*50)
    
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
