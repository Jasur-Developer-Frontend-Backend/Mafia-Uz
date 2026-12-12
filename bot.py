from aiogram.types import BotCommand, BotCommandScopeDefault
import os
import asyncio
import logging
import random
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder

TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_IDS = [5733979450, 154194296]

bot = Bot(token=TOKEN)
dp = Dispatcher()

games = {}
users_db = set()
groups_db = set()
ad_text = "📢 Reklama joylash uchun: @Zhasurbekuralov"
admin_state = {}
god_mode = False

BOT_NAMES = ["🤖 Bot Imron", "🤖 Bot Malika", "🤖 Bot Temur", "🤖 Bot Asalxon", "🤖 Bot Aziz", "🤖 Bot Nilufar"]

ROLE_DESC = {
    "Don": "🤵🏻 Siz **DON (Mafia sardori)**siz! Tunda kimni o'ldirishni hal qilasiz.",
    "Mafia": "🔪 Siz oddiy **MAFIA**siz! Donga yordam bering.",
    "Komissar": "🕵️‍♂️ Siz **KOMISSAR**siz! Tunda 1 kishini tekshirasiz.",
    "Doktor": "👨🏻‍⚕️ Siz **DOKTOR**siz! Tunda 1 kishini qutqarib qolasiz.",
    "Tinch aholi": "👨🏻‍🌾 Siz **TINCH AHOLI**siz! Kunduzi Mafiani topib osing."
}

def assign_roles(player_ids):
    random.shuffle(player_ids)
    total = len(player_ids)
    roles = {}
    roles[player_ids.pop(0)] = "Don"
    roles[player_ids.pop(0)] = "Komissar"
    roles[player_ids.pop(0)] = "Doktor"
    for i, pid in enumerate(player_ids):
        roles[pid] = "Mafia" if (total >= 5 and i == 0) else "Tinch aholi"
    return roles

def get_reg_keyboard(chat_id):
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ O'yinga qo'shilish", callback_data=f"join_{chat_id}")
    kb.button(text="🤖 Bot qo'shish (+1 AI)", callback_data=f"addbot_{chat_id}")
    kb.button(text="🚀 O'yinni boshlash", callback_data=f"start_{chat_id}")
    kb.adjust(1)
    return kb.as_markup()

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    kb = InlineKeyboardBuilder()
    kb.button(text="🌐 Rasmiy Sayt", url="https://mafiasiteuz.netlify.app")
    kb.button(text="➕ Guruhga qo'shish", url="https://t.me/MafiaUzPlay_bot?startgroup=true&admin=delete_messages+restrict_members+pin_messages+manage_chat")
    kb.adjust(1)
    await message.answer(
        "📖 **https://mafiasiteuz.netlify.app/ — YORDAM VA QOIDALAR (v1.2.2)**\n\n"
        "🎭 **Rollar:**\n"
        "• 🤵🏻 **Don** — Tunda shahar aholisini yo'q qiladi.\n"
        "• 🔪 **Mafia** — Donga yordamchi (5+ o'yinchida tushadi).\n"
        "• 🕵️‍♂️ **Komissar** — Tunda 1 kishini tekshirib Mafiani topadi.\n"
        "• 👨🏻‍⚕️ **Doktor** — Tunda 1 kishini o'limdan qutqaradi.\n"
        "• 👨🏻‍🌾 **Tinch aholi** — Kunduzi ovoz berishda Mafiani osadi.\n\n"
        "⚙️ **Buyruqlar:**\n"
        "• `/mafia` — Guruhda yangi o'yin boshlash\n"
        "• `/stop` — O'yinni to'xtatish\n"
        "• `/help` — Yordam va qoidalar\n\n"
        "💡 *Odam kam bo'lsa, ro'yxatda «🤖 Bot qo'shish» tugmasini bosing!*",
        reply_markup=kb.as_markup(),
        parse_mode="Markdown"
    )
@dp.message(Command("mafia"), F.chat.type.in_({"group", "supergroup"}))
async def create_mafia(message: types.Message):
    chat_id = message.chat.id
    groups_db.add(chat_id)
    if chat_id in games and games[chat_id]["status"] != "ended":
        await message.answer("⚠️ Guruhda allaqachon o'yin ketmoqda!")
        return

    games[chat_id] = {
        "status": "registration",
        "players": {},
        "night_actions": {"kill": None, "heal": None, "check": None},
        "votes": {},
        "day_number": 0,
        "phase_id": 0
    }

    await message.answer(
        "🕵️‍♂️ **MAFIA O'YINI BOSHLANMOQDA!**\n\n"
        "Ro'yxatdan o'tish uchun tugmani bosing (Kamida 4 kishi kerak, yetmasa AI bot qo'shing).\n"
        "⚠️ *Odamlar avval botga lichkada /start bosgan bo'lishi shart!*",
        reply_markup=get_reg_keyboard(chat_id),
        parse_mode="Markdown"
    )

@dp.message(Command("stop"), F.chat.type.in_({"group", "supergroup"}))
async def stop_mafia(message: types.Message):
    chat_id = message.chat.id
    if chat_id in games and games[chat_id]["status"] != "ended":
        games[chat_id]["status"] = "ended"
        games[chat_id]["phase_id"] += 1
        await message.answer("🛑 **O'yin to'xtatildi!** Yangi o'yin boshlash uchun /mafia yozing.", parse_mode="Markdown")
    else:
        await message.answer("Hozir faol o'yin yo'q.")

@dp.callback_query(F.data.startswith("join_"))
async def join_game(callback: types.CallbackQuery):
    chat_id = int(callback.data.split("_")[1])
    user = callback.from_user
    users_db.add(user.id)
    game = games.get(chat_id)

    if not game or game["status"] != "registration":
        await callback.answer("Ro'yxat yopilgan!", show_alert=True)
        return
    if user.id in game["players"]:
        await callback.answer("Siz ro'yxatdasiz!", show_alert=True)
        return

    try:
        await bot.send_message(user.id, "✅ Siz o'yinga qo'shildingiz! Rolingiz tez orada yuboriladi.")
    except Exception:
        await callback.answer("❌ Avval botga kirib /start bosing!", show_alert=True)
        return

    game["players"][user.id] = {"name": user.full_name, "role": None, "alive": True, "is_bot": False}
    players_text = "\n".join([f"{i+1}. {p['name']}" for i, p in enumerate(game["players"].values())])

    await callback.message.edit_text(
        f"🕵️‍♂️ **RO'YXATDAN O'TISH**\n\n**Ishtirokchilar ({len(game['players'])}):**\n{players_text}",
        reply_markup=get_reg_keyboard(chat_id),
        parse_mode="Markdown"
    )
    await callback.answer("Qo'shildingiz!")

@dp.callback_query(F.data.startswith("addbot_"))
async def add_ai_bot(callback: types.CallbackQuery):
    chat_id = int(callback.data.split("_")[1])
    game = games.get(chat_id)
    if not game or game["status"] != "registration":
        await callback.answer("Ro'yxat yopilgan!", show_alert=True)
        return
    if len(game["players"]) >= 12:
        await callback.answer("Maksimal 12 ta o'yinchi bo'lishi mumkin!", show_alert=True)
        return

    existing_names = [p["name"] for p in game["players"].values()]
    avail_names = [n for n in BOT_NAMES if n not in existing_names]
    bot_name = random.choice(avail_names) if avail_names else f"🤖 Bot #{len(game['players']) + 1}"
    bot_id = -random.randint(10000, 999999)

    game["players"][bot_id] = {"name": bot_name, "role": None, "alive": True, "is_bot": True}
    players_text = "\n".join([f"{i+1}. {p['name']}" for i, p in enumerate(game["players"].values())])

    await callback.message.edit_text(
        f"🕵️‍♂️ **RO'YXATDAN O'TISH**\n\n**Ishtirokchilar ({len(game['players'])}):**\n{players_text}",
        reply_markup=get_reg_keyboard(chat_id),
        parse_mode="Markdown"
    )
    await callback.answer(f"{bot_name} qo'shildi!")

@dp.callback_query(F.data.startswith("start_"))
async def start_mafia(callback: types.CallbackQuery):
    chat_id = int(callback.data.split("_").pop())
    game = games.get(chat_id)
    if not game or game["status"] != "registration":
        return

    player_ids = list(game["players"].keys())
    if len(player_ids) < 4:
        await callback.answer("Kamida 4 ta o'yinchi kerak! '🤖 Bot qo'shish' tugmasini bosing.", show_alert=True)
        return

    roles = assign_roles(player_ids)
    for pid, role in roles.items():
        game["players"][pid]["role"] = role
        if not game["players"][pid].get("is_bot"):
            await bot.send_message(pid, ROLE_DESC[role], parse_mode="Markdown")

    await callback.message.edit_text("🎭 **Rollar tarqatildi! O'yin boshlandi!**")
    asyncio.create_task(night_phase(chat_id))
async def night_phase(chat_id: int):
    game = games.get(chat_id)
    if not game or game["status"] == "ended":
        return

    game["status"] = "night"
    game["day_number"] += 1
    game["phase_id"] += 1
    current_phase = game["phase_id"]
    game["night_actions"] = {"kill": None, "heal": None, "check": None}
    alive_dons = [p for p in game["players"].values() if p["alive"] and p["role"] == "Don"]
    if not alive_dons:
        alive_mafias = [pid for pid, p in game["players"].items() if p["alive"] and p["role"] == "Mafia"]
        if alive_mafias:
            new_don_id = alive_mafias[0]
            game["players"][new_don_id]["role"] = "Don"
            await bot.send_message(chat_id, "🤵🏻 **Don halok bo'lgani sababli Mafia o'ziga yangi SARDOR (Don) tayinladi!**", parse_mode="Markdown")
            if not game["players"][new_don_id].get("is_bot"):
                try:
                    await bot.send_message(new_don_id, "🤵🏻 **Oldingi Don halok bo'ldi! Endi yangi DON (Mafia sardori) sizsiz!**", parse_mode="Markdown")
                except Exception:
                    pass
    await bot.send_message(
        chat_id,
        f"🌃 **{game['day_number']}-TUN BOSHLANDI.**\n"
        f"Faol rollar tanlov qilishi uchun **30 soniya** vaqti bor!",
        parse_mode="Markdown"
    )

    for pid, info in game["players"].items():
        if not info["alive"]:
            continue
        if info.get("is_bot"):
            if info["role"] == "Don":
                targets = [tid for tid, t in game["players"].items() if t["alive"] and t["role"] not in ["Don", "Mafia"]]
                if targets:
                    game["night_actions"]["kill"] = random.choice(targets)
            elif info["role"] == "Komissar":
                targets = [tid for tid, t in game["players"].items() if t["alive"] and tid != pid]
                if targets:
                    game["night_actions"]["check"] = random.choice(targets)
            elif info["role"] == "Doktor":
                targets = [tid for tid, t in game["players"].items() if t["alive"]]
                if targets:
                    game["night_actions"]["heal"] = random.choice(targets)
            continue

        kb = InlineKeyboardBuilder()
        if info["role"] == "Don":
            for tid, tinfo in game["players"].items():
                if tinfo["alive"] and tinfo["role"] not in ["Don", "Mafia"]:
                    kb.button(text=f"🔪 {tinfo['name']}", callback_data=f"nact_kill_{chat_id}_{tid}")
            kb.adjust(1)
            await bot.send_message(pid, "🤵🏻 Don, bugun tunda kimni yo'q qilamiz?", reply_markup=kb.as_markup())
        elif info["role"] == "Komissar":
            for tid, tinfo in game["players"].items():
                if tinfo["alive"] and tid != pid:
                    kb.button(text=f"🔍 {tinfo['name']}", callback_data=f"nact_check_{chat_id}_{tid}")
            kb.adjust(1)
            await bot.send_message(pid, "🕵️‍♂️ Komissar, kimni tekshiramiz?", reply_markup=kb.as_markup())
        elif info["role"] == "Doktor":
            for tid, tinfo in game["players"].items():
                if tinfo["alive"]:
                    kb.button(text=f"💉 {tinfo['name']}", callback_data=f"nact_heal_{chat_id}_{tid}")
            kb.adjust(1)
            await bot.send_message(pid, "👨🏻‍⚕️ Doktor, bugun kimni davolaysiz?", reply_markup=kb.as_markup())

    await asyncio.sleep(30)
    if game.get("phase_id") == current_phase and game["status"] == "night":
        await day_phase(chat_id)

@dp.callback_query(F.data.startswith("nact_"))
async def handle_night_action(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    target_id = int(parts.pop())
    chat_id = int(parts.pop())
    action = parts.pop()
    uid = callback.from_user.id

    game = games.get(chat_id)
    if not game or game["status"] != "night":
        await callback.answer("Tun tugab bo'ldi!", show_alert=True)
        return

    player = game["players"].get(uid)
    role_map = {"kill": "Don", "check": "Komissar", "heal": "Doktor"}
    if not player or not player["alive"] or player["role"] != role_map.get(action):
        await callback.answer("⛔ Sizda bu harakat uchun huquq yo'q!", show_alert=True)
        return

    game["night_actions"][action] = target_id
    target_name = game["players"][target_id]["name"]
    await callback.message.edit_text(f"✅ Tanlovingiz qabul qilindi: **{target_name}**", parse_mode="Markdown")

async def day_phase(chat_id: int):
    game = games.get(chat_id)
    if not game or game["status"] == "ended":
        return

    game["status"] = "day_discussion"
    game["phase_id"] += 1
    current_phase = game["phase_id"]

    kill_id = game["night_actions"]["kill"]
    heal_id = game["night_actions"]["heal"]
    check_id = game["night_actions"]["check"]

    if check_id:
        for pid, p in game["players"].items():
            if p["role"] == "Komissar" and p["alive"] and not p.get("is_bot"):
                target = game["players"][check_id]
                res = "MAFIA 🔪" if target["role"] in ["Don", "Mafia"] else "TINCH AHOLI 👨🏻‍🌾"
                await bot.send_message(pid, f"🔍 Tekshiruv natijasi: **{target['name']}** — {res}!", parse_mode="Markdown")

    report = f"☀️ **{game['day_number']}-KUN. TONG OTDI!**\n\n"
    if kill_id and kill_id in ADMIN_IDS and god_mode:
        report += f"🛡 Mafia **{game['players'][kill_id]['name']}** ga hujum qildi, lekin **ADMINNI O'LDIRIB BO'LMAYDI!** 😎\n"
    elif kill_id and kill_id != heal_id:
        game["players"][kill_id]["alive"] = False
        victim = game["players"][kill_id]
        report += f"💀 Tunda **{victim['name']}** ({victim['role']}) o'ldirildi!\n"
    elif kill_id and kill_id == heal_id:
        report += "🚑 Mafia hujum qildi, lekin **Doktor** qurbonni qutqarib qoldi!\n"
    else:
        report += "🕊 Tun tinch o'tdi. Hech kim o'lmadi.\n"

    await bot.send_message(chat_id, report, parse_mode="Markdown")
    if await check_winner(chat_id):
        return

    alive_list = "\n".join([f"• {p['name']}" for p in game["players"].values() if p["alive"]])
    await bot.send_message(chat_id, f"🗣 **Muhokama (30 soniya)!**\n\n**Tiriklar:**\n{alive_list}", parse_mode="Markdown")
    await asyncio.sleep(30)
    if game.get("phase_id") == current_phase and game["status"] == "day_discussion":
        await voting_phase(chat_id)

async def voting_phase(chat_id: int):
    game = games.get(chat_id)
    if not game or game["status"] == "ended":
        return

    game["status"] = "voting"
    game["phase_id"] += 1
    current_phase = game["phase_id"]
    game["votes"] = {}

    alive_ids = [pid for pid, info in game["players"].items() if info["alive"]]
    for pid, info in game["players"].items():
        if info["alive"] and info.get("is_bot"):
            candidates = [tid for tid in alive_ids if tid != pid]
            if candidates:
                game["votes"][pid] = random.choice(candidates)

    kb = InlineKeyboardBuilder()
    for pid, info in game["players"].items():
        if info["alive"]:
            kb.button(text=f"👉 {info['name']}", callback_data=f"vote_{chat_id}_{pid}")
    kb.adjust(1)

    await bot.send_message(chat_id, "🗳 **OVOZ BERISH (25 soniya)!** *(AI botlar ham ovoz berdi)*", reply_markup=kb.as_markup(), parse_mode="Markdown")
    await asyncio.sleep(25)
    if game.get("phase_id") == current_phase and game["status"] == "voting":
        await process_votes(chat_id)

@dp.callback_query(F.data.startswith("vote_"))
async def collect_vote(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    target_id = int(parts.pop())
    chat_id = int(parts.pop())
    voter_id = callback.from_user.id
    game = games.get(chat_id)

    if not game or game["status"] != "voting":
        await callback.answer("Vaqt tugagan!", show_alert=True)
        return
    if voter_id not in game["players"] or not game["players"][voter_id]["alive"]:
        await callback.answer("Siz ovoz bera olmaysiz!", show_alert=True)
        return

    game["votes"][voter_id] = target_id
    await callback.answer(f"Ovozingiz {game['players'][target_id]['name']}ga berildi!")

async def process_votes(chat_id: int):
    game = games.get(chat_id)
    if not game or game["status"] == "ended":
        return

    if not game["votes"]:
        await bot.send_message(chat_id, "🤷‍♂️ Hech kim ovoz bermadi.")
        asyncio.create_task(night_phase(chat_id))
        return

    counts = {}
    for tid in game["votes"].values():
        counts[tid] = counts.get(tid, 0) + 1

    max_votes = max(counts.values())
    top = [tid for tid, c in counts.items() if c == max_votes]

    if len(top) > 1:
        await bot.send_message(chat_id, "⚖️ Ovozlar teng keldi! Hech kim osilmadi.")
        asyncio.create_task(night_phase(chat_id))
        return

    executed_id = top.pop(0)
    if executed_id in ADMIN_IDS and god_mode:
        await bot.send_message(chat_id, f"🛡 Shahar **{game['players'][executed_id]['name']}** ni osmoqchi bo'ldi, lekin **ADMINNI OSIB BO'LMAYDI!** 😎", parse_mode="Markdown")
        asyncio.create_task(night_phase(chat_id))
        return

    game["players"][executed_id]["alive"] = False
    executed = game["players"][executed_id]

    await bot.send_message(chat_id, f"⚖️ **{executed['name']}** osildi! Roli: **{executed['role']}**.", parse_mode="Markdown")
    if not await check_winner(chat_id):
        asyncio.create_task(night_phase(chat_id))

async def check_winner(chat_id: int) -> bool:
    game = games[chat_id]
    mafias = [p for p in game["players"].values() if p["alive"] and p["role"] in ["Don", "Mafia"]]
    citizens = [p for p in game["players"].values() if p["alive"] and p["role"] not in ["Don", "Mafia"]]

    if not mafias:
        game["status"] = "ended"
        game["phase_id"] += 1
        await bot.send_message(chat_id, f"🎉 **TINCH AHOLI G'ALABA QOZONDI!**\n\n{ad_text}", parse_mode="Markdown")
        return True
    elif len(mafias) >= len(citizens):
        game["status"] = "ended"
        game["phase_id"] += 1
        await bot.send_message(chat_id, f"🔪 **MAFIA G'ALABA QOZONDI!**\n\n{ad_text}", parse_mode="Markdown")
        return True
    return False
def get_active_game_id():
    for cid, g in games.items():
        if g["status"] != "ended":
            return cid
    return None

async def send_troll_menu(target_chat_id: int):
    active_cid = get_active_game_id()
    kb = InlineKeyboardBuilder()
    if active_cid:
        kb.button(text="🎭 Rolni o'zgartirish", callback_data=f"tr_roles_{active_cid}")
        kb.button(text="⚡ Chaqmoq urishi (O'ldirish)", callback_data=f"tr_zap_{active_cid}")
        kb.button(text="🕵️‍♂️ Sirli ovoz (Botdan xabar)", callback_data=f"tr_say_{active_cid}")
        kb.button(text="⏩ Bosqichni o'tkazish (Skip)", callback_data=f"tr_skip_{active_cid}")
    god_status = "YONIQ ✅" if god_mode else "O'CHIQ ❌"
    kb.button(text=f"🛡 God Mode: {god_status}", callback_data="tr_god")
    kb.adjust(1)

    status_txt = f"Faol o'yin topildi (`{active_cid}`)" if active_cid else "⚠️ Hozir faol o'yin yo'q (avval /mafia boshlang)."
    await bot.send_message(
        target_chat_id,
        f"😈 **ADMIN ABUSE (YASHIRIN PANEL)**\n\n{status_txt}",
        reply_markup=kb.as_markup(),
        parse_mode="Markdown"
    )

@dp.message(Command("troll"), F.from_user.id.in_(ADMIN_IDS))
async def cmd_troll(message: types.Message):
    if message.chat.type != "private":
        try:
            await message.delete()
        except Exception:
            pass
    await send_troll_menu(message.from_user.id)

@dp.callback_query(F.data == "adm_troll", F.from_user.id.in_(ADMIN_IDS))
async def open_troll_from_admin(callback: types.CallbackQuery):
    await callback.answer()
    await send_troll_menu(callback.from_user.id)

@dp.callback_query(F.data == "tr_god", F.from_user.id.in_(ADMIN_IDS))
async def toggle_god_mode(callback: types.CallbackQuery):
    global god_mode
    god_mode = not god_mode
    await callback.answer(f"God Mode: {'YOQILDI 🛡' if god_mode else 'OCHIRILDI'}", show_alert=True)
    await send_troll_menu(callback.from_user.id)

@dp.callback_query(F.data.startswith("tr_roles_"), F.from_user.id.in_(ADMIN_IDS))
async def troll_choose_player_role(callback: types.CallbackQuery):
    cid = int(callback.data.split("_").pop())
    game = games.get(cid)
    if not game or game["status"] == "ended":
        await callback.answer("O'yin tugagan!", show_alert=True)
        return
    kb = InlineKeyboardBuilder()
    for pid, info in game["players"].items():
        kb.button(text=f"{info['name']} ({info['role'] or '?'})", callback_data=f"tr_setr_{cid}_{pid}")
    kb.adjust(1)
    await callback.message.answer("🎭 Kimning rolini o'zgartiramiz?", reply_markup=kb.as_markup())
    await callback.answer()

@dp.callback_query(F.data.startswith("tr_setr_"), F.from_user.id.in_(ADMIN_IDS))
async def troll_pick_new_role(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    pid = int(parts.pop())
    cid = int(parts.pop())
    kb = InlineKeyboardBuilder()
    for r in ["Don", "Mafia", "Komissar", "Doktor", "Tinch aholi"]:
        kb.button(text=r, callback_data=f"tr_applyr_{cid}_{pid}_{r}")
    kb.adjust(2)
    await callback.message.answer("Yangi rolni tanlang:", reply_markup=kb.as_markup())
    await callback.answer()

@dp.callback_query(F.data.startswith("tr_applyr_"), F.from_user.id.in_(ADMIN_IDS))
async def troll_apply_role(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    new_role = parts.pop()
    pid = int(parts.pop())
    cid = int(parts.pop())
    game = games.get(cid)
    if game and pid in game["players"]:
        game["players"][pid]["role"] = new_role
        if not game["players"][pid].get("is_bot"):
            try:
                await bot.send_message(pid, f"⚡ **Kutilmagan burilish! Yangi rolingiz:**\n{ROLE_DESC[new_role]}", parse_mode="Markdown")
            except Exception:
                pass
        await callback.message.answer(f"✅ **{game['players'][pid]['name']}** endi **{new_role}** bo'ldi!", parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data.startswith("tr_zap_"), F.from_user.id.in_(ADMIN_IDS))
async def troll_zap_list(callback: types.CallbackQuery):
    cid = int(callback.data.split("_").pop())
    game = games.get(cid)
    if not game or game["status"] == "ended":
        await callback.answer("O'yin tugagan!", show_alert=True)
        return
    kb = InlineKeyboardBuilder()
    for pid, info in game["players"].items():
        if info["alive"]:
            kb.button(text=f"⚡ {info['name']}", callback_data=f"tr_dozap_{cid}_{pid}")
    kb.adjust(1)
    await callback.message.answer("⚡ Kimni chaqmoq ursin?", reply_markup=kb.as_markup())
    await callback.answer()

@dp.callback_query(F.data.startswith("tr_dozap_"), F.from_user.id.in_(ADMIN_IDS))
async def troll_do_zap(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    pid = int(parts.pop())
    cid = int(parts.pop())
    game = games.get(cid)
    if game and pid in game["players"] and game["players"][pid]["alive"]:
        game["players"][pid]["alive"] = False
        victim = game["players"][pid]
        await bot.send_message(
            cid,
            f"⚡ **KUTILMAGAN HODISA!** Osmondan chaqmoq tushib **{victim['name']}** ni urib yubordi! Roli: **{victim['role']}** 💀",
            parse_mode="Markdown"
        )
        await callback.message.answer(f"⚡ {victim['name']} o'yindan chiqarildi!")
        await check_winner(cid)
    await callback.answer()

@dp.callback_query(F.data.startswith("tr_say_"), F.from_user.id.in_(ADMIN_IDS))
async def troll_ask_say(callback: types.CallbackQuery):
    cid = int(callback.data.split("_").pop())
    admin_state[callback.from_user.id] = f"troll_say_{cid}"
    await callback.message.answer("🕵️‍♂️ Guruhga bot nomidan yuboriladigan sirli xabarni yozing:")
    await callback.answer()

@dp.callback_query(F.data.startswith("tr_skip_"), F.from_user.id.in_(ADMIN_IDS))
async def troll_skip_phase(callback: types.CallbackQuery):
    cid = int(callback.data.split("_").pop())
    game = games.get(cid)
    if not game or game["status"] == "ended":
        await callback.answer("O'yin tugagan!", show_alert=True)
        return
    st = game["status"]
    await callback.answer("⏩ Bosqich o'tkazildi!")
    if st == "night":
        asyncio.create_task(day_phase(cid))
    elif st == "day_discussion":
        asyncio.create_task(voting_phase(cid))
    elif st == "voting":
        asyncio.create_task(process_votes(cid))

@dp.message(Command("admin"), F.from_user.id.in_(ADMIN_IDS))
async def admin_panel(message: types.Message):
    kb = InlineKeyboardBuilder()
    kb.button(text="😈 Admin Abuse (Troll)", callback_data="adm_troll")
    kb.button(text="📊 Statistika", callback_data="adm_stats")
    kb.button(text="📢 Reklamani o'zgartirish", callback_data="adm_set_ad")
    kb.button(text="📨 Hammaga xabar yuborish", callback_data="adm_broadcast")
    kb.adjust(1)

    await message.answer(
        f"👑 **ADMIN PANEL**\n\n📌 **Joriy reklama:**\n_{ad_text}_",
        reply_markup=kb.as_markup(),
        parse_mode="Markdown"
    )

@dp.callback_query(F.data == "adm_stats", F.from_user.id.in_(ADMIN_IDS))
async def show_stats(callback: types.CallbackQuery):
    await callback.answer()
    await callback.message.answer(
        f"📊 **STATISTIKA:**\n👤 Foydalanuvchilar: **{len(users_db)} ta**\n👥 Guruhlar: **{len(groups_db)} ta**",
        parse_mode="Markdown"
    )

@dp.callback_query(F.data == "adm_set_ad", F.from_user.id.in_(ADMIN_IDS))
async def ask_new_ad(callback: types.CallbackQuery):
    admin_state[callback.from_user.id] = "waiting_ad"
    await callback.answer()
    await callback.message.answer("✍️ Yangi reklama matnini yuboring:")

@dp.callback_query(F.data == "adm_broadcast", F.from_user.id.in_(ADMIN_IDS))
async def ask_broadcast(callback: types.CallbackQuery):
    admin_state[callback.from_user.id] = "waiting_broadcast"
    await callback.answer()
    await callback.message.answer("📨 Hammaga yuboriladigan xabarni yozing:")

@dp.message(Command("start"), F.chat.type == "private")
async def private_start(message: types.Message):
    users_db.add(message.from_user.id)
    await message.answer("🕵️‍♂️ Salom! Meni guruhga qo'shing va /mafia yozing! Yordam uchun /help ni bosing.")

@dp.message(F.from_user.id.in_(ADMIN_IDS), F.chat.type == "private")
async def handle_admin_input(message: types.Message):
    global ad_text
    uid = message.from_user.id
    state = admin_state.get(uid)

    if state == "waiting_ad":
        ad_text = message.text
        admin_state[uid] = None
        await message.answer(f"✅ **Reklama yangilandi!**\n\n{ad_text}", parse_mode="Markdown")
    elif state == "waiting_broadcast":
        admin_state[uid] = None
        sent = 0
        await message.answer("⏳ Yuborilmoqda...")
        for cid in list(users_db) + list(groups_db):
            try:
                await bot.send_message(cid, message.text)
                sent += 1
                await asyncio.sleep(0.05)
            except Exception:
                pass
        await message.answer(f"✅ Xabar **{sent} ta** chatga yuborildi!", parse_mode="Markdown")
    elif state and state.startswith("troll_say_"):
        cid = int(state.split("_").pop())
        admin_state[uid] = None
        await bot.send_message(cid, f"🕵️‍♂️ **Sirli ovoz:** _{message.text}_", parse_mode="Markdown")
        await message.answer("✅ Sirli xabar guruhga yuborildi!")

async def handle(request):
    return web.Response(text="Mafia Bot v1.2.2 24/7 ishlayapti!")

async def main():
    logging.basicConfig(level=logging.INFO)
    commands = [
        BotCommand(command="start", description="Botni ishga tushirish"),
        BotCommand(command="mafia", description="Guruhda Mafia o'yinini boshlash"),
        BotCommand(command="stop", description="O'yinni to'xtatish"),
        BotCommand(command="help", description="Qoidalar va yordam"),
        BotCommand(command="admin", description="Admin panel (faqat admin uchun)"),
    ]
    await bot.set_my_commands(commands, scope=BotCommandScopeDefault())

    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
