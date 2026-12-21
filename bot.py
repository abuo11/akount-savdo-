import asyncio, io, json, os
from html import escape
from pathlib import Path

from aiohttp import web
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from aiogram.types import (CallbackQuery, InlineKeyboardButton as B, InlineKeyboardMarkup as K,
                           InputMediaPhoto, MenuButtonWebApp, Message, WebAppInfo)
from aiogram.utils.web_app import safe_parse_webapp_init_data
from dotenv import load_dotenv

import db
from cats import CATS

load_dotenv()
TOKEN, ADMIN = os.environ["BOT_TOKEN"], int(os.environ["ADMIN_ID"])
URL = os.environ["WEBAPP_URL"]
ROOT = Path(__file__).parent
r = Router()
r.message.filter(F.chat.type == "private")

class Add(StatesGroup):
    photos = State()
    fields = State()
    price = State()

def menu():
    return K(inline_keyboard=[
        [B(text="🛍 Do‘kon", web_app=WebAppInfo(url=URL))],
        [B(text="➕ E’lon berish", callback_data="add")]])

@r.message(CommandStart())
@r.message(Command("bekor"))
async def start(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("Mirzaakbarov Akount Savdo", reply_markup=menu())

@r.callback_query(F.data == "add")
async def add(c: CallbackQuery):
    rows = [[B(text=v["name"], callback_data=f"cat:{k}")] for k, v in CATS.items()]
    await c.message.answer("Qaysi yo‘nalish?", reply_markup=K(inline_keyboard=rows))
    await c.answer()

@r.callback_query(F.data.startswith("cat:"))
async def pick(c: CallbackQuery, state: FSMContext):
    cat = c.data[4:]
    await state.set_state(Add.photos)
    await state.set_data({"cat": cat, "photos": [], "info": []})
    await c.message.answer("Skrinshotlarda parol, email va telefon ko‘rinmasin. /bekor — to‘xtatish.\n\n"
                           f"1/7: {CATS[cat]['photos'][0]}")
    await c.answer()

@r.message(Add.photos, F.photo)
async def photo(m: Message, state: FSMContext):
    d = await state.get_data()
    cat = CATS[d["cat"]]
    photos = d["photos"] + [m.photo[-1].file_id]
    await state.update_data(photos=photos)
    if len(photos) < 7:
        await m.answer(f"{len(photos)+1}/7: {cat['photos'][len(photos)]}")
    else:
        await state.set_state(Add.fields)
        await m.answer(cat["fields"][0] + "?")

@r.message(Add.fields, F.text)
async def field(m: Message, state: FSMContext):
    d = await state.get_data()
    names = CATS[d["cat"]]["fields"]
    info = d["info"] + [[names[len(d["info"])], m.text[:100]]]
    await state.update_data(info=info)
    if len(info) < len(names):
        await m.answer(names[len(info)] + "?")
    else:
        await state.set_state(Add.price)
        await m.answer("Narxi (so‘mda, faqat raqam)?")

@r.message(Add.price, F.text)
async def price(m: Message, state: FSMContext, bot: Bot):
    value = m.text.replace(" ", "")
    if not (value.isdecimal() and 0 < int(value) <= 10**10):
        return await m.answer("Faqat raqam yozing, masalan: 150000")
    d = await state.get_data()
    await state.clear()
    ad = await db.q("INSERT INTO ads(user_id,cat,photos,info,price) VALUES(?,?,?,?,?)",
                    (m.from_user.id, d["cat"], json.dumps(d["photos"]),
                     json.dumps(d["info"]), int(value)))
    await bot.send_media_group(ADMIN, [InputMediaPhoto(media=p) for p in d["photos"]])
    text = "\n".join(f"{escape(k)}: {escape(v)}" for k, v in d["info"])
    await bot.send_message(
        ADMIN, f"E’lon #{ad} ({CATS[d['cat']]['name']})\n{text}\nNarx: {value}\n"
               f"Sotuvchi: <a href='tg://user?id={m.from_user.id}'>{escape(m.from_user.full_name)}</a>",
        parse_mode="HTML", reply_markup=K(inline_keyboard=[[
            B(text="✅ Tasdiqlash", callback_data=f"ok:{ad}"),
            B(text="❌ Rad etish", callback_data=f"no:{ad}")]]))
    await m.answer("E’lon admin tekshiruviga yuborildi.", reply_markup=menu())

@r.message(Add.photos)
@r.message(Add.fields)
@r.message(Add.price)
async def wrong(m: Message):
    await m.answer("So‘ralgan ma’lumotni yuboring (skrinshot — rasm sifatida) yoki /bekor.")

@r.callback_query(F.data.regexp(r"^(ok|no):\d+$"))
async def moderate(c: CallbackQuery, bot: Bot):
    if c.from_user.id != ADMIN:
        return await c.answer()
    act, ad = c.data.split(":")
    rows = await db.q("SELECT user_id FROM ads WHERE id=? AND status='kutilmoqda'", (ad,))
    if not rows:
        return await c.answer("Allaqachon ko‘rilgan")
    status = "sotuvda" if act == "ok" else "rad etilgan"
    await db.q("UPDATE ads SET status=? WHERE id=?", (status, ad))
    await c.message.edit_reply_markup(reply_markup=None)
    await c.answer(status)
    await bot.send_message(rows[0]["user_id"], f"E’lon #{ad}: {status}")

# ---------- Mini App ----------
def user_of(req):
    try:
        return safe_parse_webapp_init_data(TOKEN, req.headers.get("X-Init-Data", "")).user
    except ValueError:
        raise web.HTTPUnauthorized()

def public(a):
    return {"id": a["id"], "cat": a["cat"], "info": json.loads(a["info"]),
            "price": a["price"], "status": a["status"]}

async def ads(req):
    u = user_of(req)
    if req.query.get("mine"):
        rows = await db.q("SELECT * FROM ads WHERE user_id=? AND status!='o‘chirilgan' ORDER BY id DESC", (u.id,))
    else:
        rows = await db.q("SELECT * FROM ads WHERE status='sotuvda' ORDER BY id DESC")
    return web.json_response([public(a) for a in rows])

async def action(req):
    u, bot = user_of(req), req.app["bot"]
    ad, act = req.match_info["id"], req.match_info["act"]
    rows = await db.q("SELECT * FROM ads WHERE id=?", (ad,))
    if not rows:
        raise web.HTTPNotFound()
    a = rows[0]
    if act == "buy" and a["status"] == "sotuvda":
        await bot.send_message(
            ADMIN, f"Xaridor: <a href='tg://user?id={u.id}'>{escape(u.first_name)}</a>\nE’lon #{ad}",
            parse_mode="HTML")
    elif act in ("sold", "delete") and u.id in (a["user_id"], ADMIN):
        await db.q("UPDATE ads SET status=? WHERE id=?",
                   ("sotildi" if act == "sold" else "o‘chirilgan", ad))
    else:
        raise web.HTTPForbidden()
    return web.json_response({"ok": True})

async def image(req):
    ad, n = req.match_info["id"], int(req.match_info["n"])
    # faqat tasdiqlangan e'lon rasmlari ochiq
    rows = await db.q("SELECT photos FROM ads WHERE id=? AND status IN ('sotuvda','sotildi')", (ad,))
    photos = json.loads(rows[0]["photos"]) if rows else []
    if n >= len(photos):
        raise web.HTTPNotFound()
    buf = await req.app["bot"].download(photos[n], destination=io.BytesIO())
    return web.Response(body=buf.getvalue(), content_type="image/jpeg",
                        headers={"Cache-Control": "max-age=3600"})

async def main():
    await db.init()
    bot = Bot(TOKEN)
    app = web.Application()
    app["bot"] = bot
    app.add_routes([
        web.get("/", lambda _: web.FileResponse(ROOT / "web/index.html")),
        web.get("/api/cats", lambda _: web.json_response({k: v["name"] for k, v in CATS.items()})),
        web.get("/api/ads", ads),
        web.post(r"/api/ads/{id:\d+}/{act}", action),
        web.get(r"/img/{id:\d+}/{n:\d+}", image),
        web.static("/logos", ROOT / "logos")])
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "8080"))).start()
    await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Do‘kon", web_app=WebAppInfo(url=URL)))
    dp = Dispatcher(storage=MemoryStorage(), events_isolation=SimpleEventIsolation())
    dp.include_router(r)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
