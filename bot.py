"""Telegram bot: Blok test (BMB uslubidagi) va Son topish o‘yini.

Ishga tushirish:  py bot.py
Token .env faylidan (BOT_TOKEN=...) yoki BOT_TOKEN muhit o‘zgaruvchisidan o‘qiladi.

Fayl ikki qismdan iborat:
  1. Bot mantiqi — oddiy (sinxron) funksiyalar. O‘yinchi holatini o‘zgartiradi va
     yuboriladigan javoblar ro‘yxatini qaytaradi. Telegram bilan o‘zi gaplashmaydi,
     shuning uchun uni tokensiz ham sinash mumkin.
  2. Telegram ishlovchilari (handler) — xabarni qabul qiladi, mantiqni chaqiradi
     va javoblarni yuboradi.

O‘yin qoidalari oyin.py dan, rekordlar storage.py dan olinadi.
"""

import asyncio
import html
import logging
import os
import random
import sys

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramNetworkError,
    TelegramUnauthorizedError,
)
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    BotCommand,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.utils.token import TokenValidationError

import oyin
import storage

ENV_FAYLI = storage.PAPKA / ".env"
TOKEN_NAMUNASI = "bu_yerga_tokenni_yozing"

# Har bir o‘yinchining davom etayotgan o‘yini: foydalanuvchi_id -> holat (lug‘at).
# Xotirada saqlanadi: bot qayta ishga tushsa, chala o‘yinlar yo‘qoladi (rekordlar qoladi).
OYINLAR = {}

# Admin (savol qo‘shish/o‘chirish) Telegram id'si — main() da .env dan o‘qib qo‘yiladi.
ADMIN_ID = None

# Telegram bitta xabarda 4096 belgigacha qabul qiladi; teglar uchun zaxira qoldiramiz
XABAR_CHEGARASI = 3800
# Admin o‘chirish ro‘yxatida har savol matnidan nechta belgi ko‘rsatiladi
ADMIN_SAVOL_KORINISH_UZUNLIGI = 200

logger = logging.getLogger("oyin_bot")


# ======================================================= 1. BOT MANTIQI

def tugma(matn, malumot):
    """Bitta inline tugma yasaydi."""
    return InlineKeyboardButton(text=matn, callback_data=malumot)


def menyu_klaviaturasi():
    """Bosh menyu tugmalari."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [tugma("📝 Blok test", "menyu:blok")],
        [tugma("🔢 Son topish", "menyu:son")],
        [tugma("🏆 Rekordlar", "menyu:rekordlar")],
    ])


def son_daraja_klaviaturasi():
    """Son topish darajalarini tanlash tugmalari."""
    qatorlar = []
    for raqam, daraja in oyin.DARAJALAR.items():
        matn = f"{daraja['nomi']} (1–{daraja['eng_katta']}, {daraja['urinishlar']} urinish)"
        qatorlar.append([tugma(matn, f"daraja:{raqam}")])
    return InlineKeyboardMarkup(inline_keyboard=qatorlar)


def variant_klaviaturasi(savol_raqami):
    """Savol uchun A B C D tugmalari. Savol raqami eski tugmalarni ajratish uchun."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [tugma(harf, f"javob:{savol_raqami}:{harf}") for harf in oyin.VARIANT_HARFLARI]
    ])


def ozgarmas(matn):
    """Foydalanuvchi yoki fayldan kelgan matnni HTML belgilaridan himoyalaydi."""
    return html.escape(str(matn))


def qisqartirish(matn, eng_kop):
    """Matn eng_kop belgidan uzun bo‘lsa, kesib oxiriga "…" qo‘shadi."""
    matn = str(matn)
    if len(matn) <= eng_kop:
        return matn
    return matn[:eng_kop - 1] + "…"


def qatorlarni_bolaklash(qatorlar, chegara=None):
    """Qatorlarni har biri `chegara` belgidan oshmaydigan xabar matnlariga bo‘ladi.

    Qator o‘rtasidan kesilmaydi (HTML teglar buzilmasligi uchun). Bitta qatorning
    o‘zi chegaradan uzun bo‘lsa — ValueError: buni chaqiruvchi oldindan qisqartirishi kerak.
    """
    chegara = chegara or XABAR_CHEGARASI
    bolaklar = []
    joriy = ""
    for qator in qatorlar:
        if len(qator) > chegara:
            raise ValueError(f"Qator {len(qator)} belgi — {chegara} dan uzun, avval qisqartiring.")
        yangi = f"{joriy}\n{qator}" if joriy else qator
        if len(yangi) > chegara:
            bolaklar.append(joriy)
            yangi = qator
        joriy = yangi
    if joriy:
        bolaklar.append(joriy)
    return bolaklar


def menyu_javobi(boshidagi_matn="Qaysi o‘yinni o‘ynaymiz?"):
    """Bosh menyuni ko‘rsatadigan javob."""
    return [(boshidagi_matn, menyu_klaviaturasi())]


def menyuni_ochish(foydalanuvchi_id):
    """/start yoki /menu: chala o‘yin bo‘lsa to‘xtatadi va menyuni ko‘rsatadi."""
    if OYINLAR.pop(foydalanuvchi_id, None) is not None:
        return menyu_javobi("Joriy o‘yin to‘xtatildi.\n\nQaysi o‘yinni o‘ynaymiz?")
    return menyu_javobi(
        "Assalomu alaykum! 👋\n"
        "📝 <b>Blok test</b> — 1-fan va 2-fanni tanlaysiz, majburiy fanlar qo‘shiladi.\n"
        "🔢 <b>Son topish</b> — men son o‘ylayman, siz topasiz.\n\n"
        "Qaysi o‘yinni o‘ynaymiz?"
    )


# ------------------------------------------------------------ blok test

def blok_savol_korinishi(holat):
    """Blok testning joriy savolini matn va A–D tugmalari bilan qaytaradi."""
    raqam = holat["joriy"]
    element = holat["test"][raqam]
    savol = element["savol"]
    jami = len(holat["test"])
    sarlavha = f"<b>{raqam + 1}/{jami}</b> · {ozgarmas(element['fan'])}"
    qatorlar = [sarlavha, ozgarmas(savol["savol"]), ""]
    for harf, variant in zip(oyin.VARIANT_HARFLARI, savol["variantlar"]):
        qatorlar.append(f"<b>{harf})</b> {ozgarmas(variant)}")
    return ("\n".join(qatorlar), variant_klaviaturasi(raqam))


def blok_otish_xabari(holat):
    """Yangi fan boshlanganda ko‘rsatiladigan xabar (o‘sha savoldan oldin). Yo‘q bo‘lsa None."""
    joriy = holat["joriy"]
    if joriy == 0:
        return None
    hozirgi = holat["test"][joriy]
    oldingi = holat["test"][joriy - 1]
    # Ayni bir fan va bo‘lim ichida bo‘lsa — xabar kerak emas
    if hozirgi["fan"] == oldingi["fan"] and hozirgi["bolim"] == oldingi["bolim"]:
        return None
    fan = ozgarmas(hozirgi["fan"])
    if hozirgi["bolim"] == "asosiy2":
        return f"➡️ <b>Siz 2-fanga o‘tdingiz:</b> {fan} (×2.1 ball)"
    if hozirgi["bolim"] == "majburiy":
        return f"➡️ <b>Majburiy fan:</b> {fan} (×1.1 ball)"
    return f"➡️ <b>Yangi fan:</b> {fan}"


def blok_fanlar_klaviaturasi(fanlar, prefiks):
    """Fan tanlash tugmalari (ikkitadan bir qatorda). Tugma ma'lumoti indeks bilan."""
    qatorlar = []
    juft = []
    for indeks, fan in enumerate(fanlar):
        juft.append(tugma(fan, f"{prefiks}:{indeks}"))
        if len(juft) == 2:
            qatorlar.append(juft)
            juft = []
    if juft:
        qatorlar.append(juft)
    return InlineKeyboardMarkup(inline_keyboard=qatorlar)


def blok_fan1_sorash(foydalanuvchi_id, ism):
    """Blok testni boshlaydi: 1-fanni tanlashni so‘raydi."""
    try:
        fanlar = oyin.asosiy_fanlar_royxati()
    except storage.SavollarXatosi as xato:
        logger.error("Blok testni boshlab bo‘lmadi: %s", xato)
        return menyu_javobi(f"✖ Blok testni boshlab bo‘lmadi: {ozgarmas(xato)}")

    if len(fanlar) < 2:
        return menyu_javobi("Blok test uchun kamida 2 ta asosiy fan kerak. "
                            "Admin /admin orqali savol qo‘shsin.")

    OYINLAR[foydalanuvchi_id] = {"tur": "blok_fan1", "ism": ism}
    return [("📝 <b>Blok test</b>. 1-fanni (asosiy, ×3.1 ball) tanlang:",
             blok_fanlar_klaviaturasi(fanlar, "bfan1"))]


def blok_fan1_tanlandi(foydalanuvchi_id, indeks):
    """1-fan tanlangach, 2-fanni so‘raydi. Kutilmagan/noto‘g‘ri bo‘lsa None."""
    holat = OYINLAR.get(foydalanuvchi_id)
    if holat is None or holat["tur"] != "blok_fan1":
        return None
    try:
        fanlar = oyin.asosiy_fanlar_royxati()
    except storage.SavollarXatosi as xato:
        OYINLAR.pop(foydalanuvchi_id, None)
        return menyu_javobi(f"✖ Blok testni boshlab bo‘lmadi: {ozgarmas(xato)}")
    if not 0 <= indeks < len(fanlar):
        return None

    fan1 = fanlar[indeks]
    qolgan = [fan for fan in fanlar if fan != fan1]
    OYINLAR[foydalanuvchi_id] = {"tur": "blok_fan2", "ism": holat["ism"],
                                 "fan1": fan1, "qolgan": qolgan}
    return [(f"1-fan: <b>{ozgarmas(fan1)}</b>. Endi 2-fanni (×2.1 ball) tanlang:",
             blok_fanlar_klaviaturasi(qolgan, "bfan2"))]


def blok_fan2_tanlandi(foydalanuvchi_id, indeks):
    """2-fan tanlangach, blok testni boshlaydi. Kutilmagan/noto‘g‘ri bo‘lsa None."""
    holat = OYINLAR.get(foydalanuvchi_id)
    if holat is None or holat["tur"] != "blok_fan2":
        return None
    qolgan = holat["qolgan"]
    if not 0 <= indeks < len(qolgan):
        return None
    return blok_testni_boshlash(foydalanuvchi_id, holat["ism"], holat["fan1"], qolgan[indeks])


def blok_testni_boshlash(foydalanuvchi_id, ism, fan1, fan2):
    """Tanlangan fanlar bo‘yicha blok testni tuzadi va birinchi savolni qaytaradi."""
    try:
        test = oyin.blok_test_tuzish(fan1, fan2, kalit=str(foydalanuvchi_id))
    except storage.SavollarXatosi as xato:
        logger.error("Blok testni boshlab bo‘lmadi: %s", xato)
        OYINLAR.pop(foydalanuvchi_id, None)
        return menyu_javobi(f"✖ Blok testni boshlab bo‘lmadi: {ozgarmas(xato)}")

    if not test:
        OYINLAR.pop(foydalanuvchi_id, None)
        return menyu_javobi("Bu fanlar bo‘yicha savol topilmadi.\n\nQaysi o‘yinni o‘ynaymiz?")

    holat = {"tur": "blok_test", "ism": ism, "fan1": fan1, "fan2": fan2,
             "test": test, "joriy": 0,
             "toplangan": {"asosiy1": 0, "asosiy2": 0, "majburiy": 0}}
    OYINLAR[foydalanuvchi_id] = holat

    majburiy = ", ".join(oyin.MAJBURIY_FANLAR)
    intro = (f"📝 <b>Blok test boshlandi!</b>\n"
             f"1-fan: <b>{ozgarmas(fan1)}</b> (×3.1)\n"
             f"2-fan: <b>{ozgarmas(fan2)}</b> (×2.1)\n"
             f"Majburiy: {ozgarmas(majburiy)} (×1.1)\n"
             f"Jami {len(test)} ta savol. Har savolga javob bering — oxirida ball chiqadi.")
    return [(intro, None), blok_savol_korinishi(holat)]


def blok_javobini_qabul_qilish(foydalanuvchi_id, harf, savol_raqami=None):
    """Blok test javobini qabul qiladi, keyingi savolni yoki yakunni qaytaradi.

    savol_raqami joriy savolga mos kelmasa (eski tugma bosilgan) None qaytaradi.
    """
    holat = OYINLAR.get(foydalanuvchi_id)
    if holat is None or holat["tur"] != "blok_test":
        return None
    if savol_raqami is not None and savol_raqami != holat["joriy"]:
        return None

    element = holat["test"][holat["joriy"]]
    if oyin.javob_togrimi(element["savol"], harf):
        holat["toplangan"][element["bolim"]] += 1

    holat["joriy"] += 1
    if holat["joriy"] < len(holat["test"]):
        javoblar = []
        otish = blok_otish_xabari(holat)
        if otish:
            javoblar.append((otish, None))
        javoblar.append(blok_savol_korinishi(holat))
        return javoblar
    return blok_yakuni(foydalanuvchi_id, holat)


def blok_yakuni(foydalanuvchi_id, holat):
    """Blok test tugagach, bo‘limlar bo‘yicha natija va umumiy ballni qaytaradi."""
    del OYINLAR[foydalanuvchi_id]
    toplangan = holat["toplangan"]
    jami_bolim = {"asosiy1": 0, "asosiy2": 0, "majburiy": 0}
    for element in holat["test"]:
        jami_bolim[element["bolim"]] += 1

    ball = oyin.blok_umumiy_ball(toplangan)
    a1 = round(toplangan["asosiy1"] * oyin.BLOK_BALLAR["asosiy1"], 1)
    a2 = round(toplangan["asosiy2"] * oyin.BLOK_BALLAR["asosiy2"], 1)
    mj = round(toplangan["majburiy"] * oyin.BLOK_BALLAR["majburiy"], 1)

    matn = (
        "🏁 <b>Blok test yakuni</b>\n\n"
        f"1-fan ({ozgarmas(holat['fan1'])}): "
        f"{toplangan['asosiy1']}/{jami_bolim['asosiy1']} × 3.1 = <b>{a1}</b>\n"
        f"2-fan ({ozgarmas(holat['fan2'])}): "
        f"{toplangan['asosiy2']}/{jami_bolim['asosiy2']} × 2.1 = <b>{a2}</b>\n"
        f"Majburiy fanlar: "
        f"{toplangan['majburiy']}/{jami_bolim['majburiy']} × 1.1 = <b>{mj}</b>\n\n"
        f"🎯 <b>Jami: {ball} ball</b>"
    )
    orin = storage.blok_natijasini_qoshish(holat["ism"], ball, holat["fan1"], holat["fan2"])
    matn += f"\n{oyin.rekord_orni_matni(orin)}"
    return menyu_javobi(matn + "\n\nYana o‘ynaymizmi?")


# --------------------------------------------------------- son topish

def son_topishni_boshlash(foydalanuvchi_id, ism):
    """Son topish uchun daraja tanlashni so‘raydi."""
    OYINLAR[foydalanuvchi_id] = {"tur": "son_daraja", "ism": ism}
    return [("🔢 <b>Son topish</b>. Qiyinlik darajasini tanlang:", son_daraja_klaviaturasi())]


def son_daraja_tanlandi(foydalanuvchi_id, raqam):
    """Tanlangan darajada son o‘ylaydi. Kutilmayotgan bo‘lsa None qaytaradi."""
    holat = OYINLAR.get(foydalanuvchi_id)
    if holat is None or holat["tur"] != "son_daraja":
        return None

    daraja = oyin.DARAJALAR[raqam]
    OYINLAR[foydalanuvchi_id] = {
        "tur": "son_topish",
        "ism": holat["ism"],
        "daraja": daraja,
        "yashirin_son": random.randint(1, daraja["eng_katta"]),
        "urinish": 0,
    }
    return [(f"<b>{daraja['nomi']}</b>: men 1 dan {daraja['eng_katta']} gacha son o‘yladim.\n"
             f"Sizda {daraja['urinishlar']} ta urinish bor. Taxminingizni yozing:", None)]


def taxminni_qabul_qilish(foydalanuvchi_id, taxmin):
    """To‘g‘ri kiritilgan taxminni baholaydi va maslahat yoki yakunni qaytaradi."""
    holat = OYINLAR[foydalanuvchi_id]
    daraja = holat["daraja"]
    holat["urinish"] += 1
    natija = oyin.taxminni_baholash(taxmin, holat["yashirin_son"])

    if natija == "topildi":
        del OYINLAR[foydalanuvchi_id]
        orin = storage.son_topish_natijasini_qoshish(daraja["kalit"], holat["ism"], holat["urinish"])
        return menyu_javobi(
            f"🎉 Topdingiz! Son <b>{holat['yashirin_son']}</b> edi. "
            f"Urinishlar: {holat['urinish']}.\n{oyin.rekord_orni_matni(orin)}\n\nYana o‘ynaymizmi?"
        )

    qolgan = daraja["urinishlar"] - holat["urinish"]
    if qolgan == 0:
        del OYINLAR[foydalanuvchi_id]
        return menyu_javobi(
            f"{oyin.MASLAHATLAR[natija]}\n\n"
            f"😔 Urinishlar tugadi. Men <b>{holat['yashirin_son']}</b> sonini o‘ylagan edim.\n\n"
            "Yana o‘ynaymizmi?"
        )

    return [(f"{oyin.MASLAHATLAR[natija]}\nQolgan urinishlar: {qolgan}", None)]


# ----------------------------------------------------- matnli xabarlar

def matnni_qayta_ishlash(foydalanuvchi_id, matn):
    """O‘yinchi yozgan matnni joriy o‘yin holatiga qarab qayta ishlaydi.

    Har qanday matn (harf, noto‘g‘ri variant, katta son) xato xabari bilan javob oladi —
    bot yiqilmaydi va urinish sarflanmaydi.
    """
    holat = OYINLAR.get(foydalanuvchi_id)

    if holat is None:
        return menyu_javobi("Menyudan o‘yin tanlang:")

    if holat["tur"] == "blok_fan1":
        try:
            fanlar = oyin.asosiy_fanlar_royxati()
        except storage.SavollarXatosi as xato:
            OYINLAR.pop(foydalanuvchi_id, None)
            return menyu_javobi(f"✖ Blok testni boshlab bo‘lmadi: {ozgarmas(xato)}")
        raqam, xato = oyin.butun_songa_aylantirish(matn, 1, len(fanlar))
        if xato is not None:
            return [(f"{ozgarmas(xato)}\nFanni tugma orqali tanlang.",
                     blok_fanlar_klaviaturasi(fanlar, "bfan1"))]
        return blok_fan1_tanlandi(foydalanuvchi_id, raqam - 1)

    if holat["tur"] == "blok_fan2":
        qolgan = holat["qolgan"]
        raqam, xato = oyin.butun_songa_aylantirish(matn, 1, len(qolgan))
        if xato is not None:
            return [(f"{ozgarmas(xato)}\nFanni tugma orqali tanlang.",
                     blok_fanlar_klaviaturasi(qolgan, "bfan2"))]
        return blok_fan2_tanlandi(foydalanuvchi_id, raqam - 1)

    if holat["tur"] == "blok_test":
        harf, xato = oyin.variantni_aniqlash(matn)
        if xato is not None:
            return [(ozgarmas(xato), None)]
        return blok_javobini_qabul_qilish(foydalanuvchi_id, harf)

    if holat["tur"] == "son_daraja":
        raqam, xato = oyin.butun_songa_aylantirish(matn, 1, len(oyin.DARAJALAR))
        if xato is not None:
            return [(f"{ozgarmas(xato)}\nDarajani tugma orqali tanlang.", son_daraja_klaviaturasi())]
        return son_daraja_tanlandi(foydalanuvchi_id, raqam)

    if holat["tur"] == "son_topish":
        taxmin, xato = oyin.butun_songa_aylantirish(matn, 1, holat["daraja"]["eng_katta"])
        if xato is not None:
            return [(f"{ozgarmas(xato)}\n(Urinish sarflanmadi.)", None)]
        return taxminni_qabul_qilish(foydalanuvchi_id, taxmin)

    # Admin savol qo‘shish/o‘chirish suhbatining qadamlari
    if holat["tur"].startswith("admin_"):
        return admin_matnni_qayta_ishlash(foydalanuvchi_id, holat["tur"], matn)

    # Bu yerga kelinmasligi kerak — kelsa, xatoni yashirmasdan ko‘rsatamiz
    raise ValueError(f"Noma'lum o‘yin holati: {holat['tur']!r}")


def rekordlar_javobi():
    """Rekordlar jadvalini qaytaradi (<pre> — ustunlar tekis turishi uchun)."""
    return menyu_javobi(f"🏆 <b>Rekordlar</b>\n<pre>{ozgarmas(oyin.rekordlar_matni())}</pre>")


def oyinchi_ismi(foydalanuvchi):
    """Telegram foydalanuvchisining ismini rekordlar uchun qaytaradi (20 belgigacha)."""
    ism = (foydalanuvchi.full_name or "").strip() or foydalanuvchi.username or "O‘yinchi"
    return ism[:20]


# -------------------------------------------------------------- admin panel

def admin_tekshir(foydalanuvchi_id):
    """Foydalanuvchi admin (ADMIN_ID) ekanligini tekshiradi."""
    return ADMIN_ID is not None and foydalanuvchi_id == ADMIN_ID


def admin_klaviaturasi():
    """Admin panel amallari tugmalari."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [tugma("➕ Savol qo‘shish", "admin:qosh")],
        [tugma("🗑 Savol o‘chirish", "admin:ochir")],
        [tugma("📊 Savollar soni", "admin:stat")],
        [tugma("⬅️ Chiqish", "admin:chiq")],
    ])


def admin_menyusi(foydalanuvchi_id):
    """Admin panelni ochadi (chala amalni to‘xtatib)."""
    OYINLAR.pop(foydalanuvchi_id, None)
    return [("🔧 <b>Admin panel</b>. Amalni tanlang:", admin_klaviaturasi())]


def admin_qoshishni_boshlash(foydalanuvchi_id):
    """Savol qo‘shish suhbatini boshlaydi: avval mavzuni so‘raydi."""
    OYINLAR[foydalanuvchi_id] = {"tur": "admin_mavzu", "yangi": {}}
    return [("➕ <b>Yangi savol.</b> Mavzu (fan) nomini yozing (masalan: Fizika):", None)]


def admin_ochirishni_boshlash(foydalanuvchi_id):
    """O‘chirish suhbatini boshlaydi: statistikani ko‘rsatib, mavzuni so‘raydi."""
    try:
        stat = oyin.statistika_matni()
    except storage.SavollarXatosi as xato:
        return [(f"✖ Savollarni o‘qib bo‘lmadi: {ozgarmas(xato)}", admin_klaviaturasi())]
    OYINLAR[foydalanuvchi_id] = {"tur": "admin_ochir_mavzu"}
    return [(f"🗑 <b>O‘chirish.</b> Qaysi mavzudan o‘chirasiz? Mavzu nomini yozing:\n\n"
             f"<pre>{ozgarmas(stat)}</pre>", None)]


def admin_statistika():
    """Savollar bankining statistikasini qaytaradi."""
    try:
        stat = oyin.statistika_matni()
    except storage.SavollarXatosi as xato:
        return [(f"✖ Savollarni o‘qib bo‘lmadi: {ozgarmas(xato)}", admin_klaviaturasi())]
    return [(f"📊 <b>Savollar soni</b>\n<pre>{ozgarmas(stat)}</pre>", admin_klaviaturasi())]


def admin_matnni_qayta_ishlash(foydalanuvchi_id, tur, matn):
    """Admin savol qo‘shish/o‘chirish suhbatining har bir qadamini qayta ishlaydi."""
    if tur == "admin_mavzu":
        return _admin_mavzu_qabul(foydalanuvchi_id, matn)
    if tur == "admin_daraja":
        return _admin_daraja_qabul(foydalanuvchi_id, matn)
    if tur == "admin_savol":
        return _admin_savol_qabul(foydalanuvchi_id, matn)
    if tur == "admin_variant":
        return _admin_variant_qabul(foydalanuvchi_id, matn)
    if tur == "admin_togri":
        return _admin_togri_qabul(foydalanuvchi_id, matn)
    if tur == "admin_ochir_mavzu":
        return _admin_ochir_mavzu_qabul(foydalanuvchi_id, matn)
    if tur == "admin_ochir_raqam":
        return _admin_ochir_raqam_qabul(foydalanuvchi_id, matn)
    raise ValueError(f"Noma'lum admin holati: {tur!r}")


def _admin_mavzu_qabul(foydalanuvchi_id, matn):
    mavzu = matn.strip()
    if not mavzu:
        return [("Mavzu bo‘sh bo‘lmasin. Mavzu nomini yozing:", None)]
    if len(mavzu) > 30:
        return [("Mavzu 30 belgidan oshmasin. Qayta yozing:", None)]
    OYINLAR[foydalanuvchi_id]["yangi"]["mavzu"] = mavzu
    OYINLAR[foydalanuvchi_id]["tur"] = "admin_daraja"
    return [("Darajani yozing: <b>oson</b>, <b>orta</b> yoki <b>qiyin</b>", None)]


def _admin_daraja_qabul(foydalanuvchi_id, matn):
    daraja = matn.strip().lower()
    if daraja not in oyin.QIYINLIK_DARAJALARI:
        return [("Daraja oson / orta / qiyin dan biri bo‘lsin. Qayta yozing:", None)]
    OYINLAR[foydalanuvchi_id]["yangi"]["daraja"] = daraja
    OYINLAR[foydalanuvchi_id]["tur"] = "admin_savol"
    return [("Endi <b>savol matnini</b> yozing:", None)]


def _admin_savol_qabul(foydalanuvchi_id, matn):
    savol = matn.strip()
    if not savol:
        return [("Savol matni bo‘sh bo‘lmasin. Qayta yozing:", None)]
    OYINLAR[foydalanuvchi_id]["yangi"]["savol"] = savol
    OYINLAR[foydalanuvchi_id]["yangi"]["variantlar"] = []
    OYINLAR[foydalanuvchi_id]["tur"] = "admin_variant"
    return [("<b>A</b> variantini yozing:", None)]


def _admin_variant_qabul(foydalanuvchi_id, matn):
    variantlar = OYINLAR[foydalanuvchi_id]["yangi"]["variantlar"]
    variant = matn.strip()
    if not variant:
        harf = oyin.VARIANT_HARFLARI[len(variantlar)]
        return [(f"{harf} varianti bo‘sh bo‘lmasin. Qayta yozing:", None)]
    variantlar.append(variant)
    if len(variantlar) < 4:
        harf = oyin.VARIANT_HARFLARI[len(variantlar)]
        return [(f"<b>{harf}</b> variantini yozing:", None)]
    OYINLAR[foydalanuvchi_id]["tur"] = "admin_togri"
    return [("To‘g‘ri javob harfini yozing (A/B/C/D):", None)]


def _admin_togri_qabul(foydalanuvchi_id, matn):
    harf, xato = oyin.variantni_aniqlash(matn)
    if xato is not None:
        return [(f"{ozgarmas(xato)}\nTo‘g‘ri javob (A/B/C/D) ni yozing:", None)]
    yangi = OYINLAR[foydalanuvchi_id]["yangi"]
    yangi["togri"] = harf
    try:
        jami = storage.savol_qoshish(yangi)
    except storage.SavollarXatosi as xato:
        OYINLAR.pop(foydalanuvchi_id, None)
        return [(f"✖ Savol qo‘shilmadi: {ozgarmas(xato)}", admin_klaviaturasi())]
    OYINLAR.pop(foydalanuvchi_id, None)
    return [(f"✅ Savol qo‘shildi! Bankda endi {jami} ta savol bor.", admin_klaviaturasi())]


def _admin_ochir_mavzu_qabul(foydalanuvchi_id, matn):
    mavzu = matn.strip()
    try:
        savollar = storage.savollarni_oqish()
    except storage.SavollarXatosi as xato:
        OYINLAR.pop(foydalanuvchi_id, None)
        return [(f"✖ Savollarni o‘qib bo‘lmadi: {ozgarmas(xato)}", admin_klaviaturasi())]

    tanlangan = [savol for savol in savollar if savol["mavzu"].lower() == mavzu.lower()]
    if not tanlangan:
        return [(f"'{ozgarmas(mavzu)}' mavzusi topilmadi. Mavzu nomini qayta yozing:", None)]

    OYINLAR[foydalanuvchi_id]["tur"] = "admin_ochir_raqam"
    # Savolni id bo‘yicha o‘chiramiz — oraliqda fayl o‘zgarsa ham to‘g‘ri savol o‘chadi
    OYINLAR[foydalanuvchi_id]["idlar"] = [oyin.savol_id(savol) for savol in tanlangan]
    qatorlar = [f"<b>{ozgarmas(mavzu)}</b> savollari:"]
    for raqam, savol in enumerate(tanlangan, start=1):
        qisqa = qisqartirish(savol["savol"], ADMIN_SAVOL_KORINISH_UZUNLIGI)
        qatorlar.append(f"{raqam}. ({oyin.daraja_nomi(savol['daraja'])}) {ozgarmas(qisqa)}")
    qatorlar.append("\nO‘chirmoqchi savolingiz <b>raqamini</b> yozing:")
    # Ro‘yxat Telegram chegarasidan uzun bo‘lishi mumkin — bir necha xabarga bo‘lamiz
    return [(bolak, None) for bolak in qatorlarni_bolaklash(qatorlar)]


def _admin_ochir_raqam_qabul(foydalanuvchi_id, matn):
    idlar = OYINLAR[foydalanuvchi_id]["idlar"]
    raqam, xato = oyin.butun_songa_aylantirish(matn, 1, len(idlar))
    if xato is not None:
        return [(f"{ozgarmas(xato)}\nO‘chiriladigan savol raqamini yozing:", None)]

    nishon_id = idlar[raqam - 1]
    try:
        savollar = storage.savollarni_oqish()
    except storage.SavollarXatosi as xato:
        OYINLAR.pop(foydalanuvchi_id, None)
        return [(f"✖ Savollarni o‘qib bo‘lmadi: {ozgarmas(xato)}", admin_klaviaturasi())]

    indeks = next((i for i, savol in enumerate(savollar) if oyin.savol_id(savol) == nishon_id), None)
    OYINLAR.pop(foydalanuvchi_id, None)
    if indeks is None:
        return [("✖ Savol topilmadi (balki allaqachon o‘chirilgan).", admin_klaviaturasi())]
    ochirilgan = storage.savol_ochirish(indeks)
    return [(f"✅ O‘chirildi: {ozgarmas(ochirilgan['savol'])}", admin_klaviaturasi())]


# ================================================ 2. TELEGRAM ISHLOVCHILARI

router = Router()


async def javoblarni_yuborish(xabar, javoblar):
    """Mantiq qaytargan (matn, klaviatura) juftliklarini birma-bir yuboradi."""
    for matn, klaviatura in javoblar:
        await xabar.answer(matn, reply_markup=klaviatura)


async def tugmalarni_olib_tashlash(xabar):
    """Bosilgan xabardagi tugmalarni olib tashlaydi, toki ular qayta bosilmasin."""
    if xabar.reply_markup is None:
        return
    try:
        await xabar.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest as xato:
        if "message is not modified" in str(xato):
            # Tugmalar allaqachon olib tashlangan (tugma ikki marta bosilgan) — kutilgan holat
            return
        # Masalan, xabar juda eski bo‘lsa. O‘yin davom etaveradi, lekin xato logda ko‘rinadi.
        logger.warning("Tugmalarni olib tashlab bo‘lmadi: %s", xato)


@router.message(CommandStart())
@router.message(Command("menu"))
async def start_buyrugi(xabar: Message):
    await javoblarni_yuborish(xabar, menyuni_ochish(xabar.from_user.id))


@router.message(Command("bekor"))
async def bekor_buyrugi(xabar: Message):
    if OYINLAR.pop(xabar.from_user.id, None) is None:
        await javoblarni_yuborish(xabar, menyu_javobi("Hozir o‘yin yo‘q."))
    else:
        await javoblarni_yuborish(xabar, menyu_javobi("O‘yin to‘xtatildi."))


@router.message(Command("myid"))
async def myid_buyrugi(xabar: Message):
    # Admin id'ini aniqlash uchun: shu raqamni .env dagi ADMIN_ID ga yozasiz
    await xabar.answer(f"Sizning Telegram id'ingiz: <code>{xabar.from_user.id}</code>")


@router.message(Command("admin"))
async def admin_buyrugi(xabar: Message):
    if not admin_tekshir(xabar.from_user.id):
        await xabar.answer(
            "Bu buyruq faqat admin uchun. /myid bilan id'ingizni biling va uni "
            ".env faylidagi ADMIN_ID ga yozing."
        )
        return
    await javoblarni_yuborish(xabar, admin_menyusi(xabar.from_user.id))


@router.callback_query(F.data.startswith("admin:"))
async def admin_tugmasi(sorov: CallbackQuery):
    if not admin_tekshir(sorov.from_user.id):
        await sorov.answer("Faqat admin uchun.", show_alert=True)
        return

    amal = sorov.data.split(":", 1)[1]
    if amal == "qosh":
        javoblar = admin_qoshishni_boshlash(sorov.from_user.id)
    elif amal == "ochir":
        javoblar = admin_ochirishni_boshlash(sorov.from_user.id)
    elif amal == "stat":
        javoblar = admin_statistika()
    elif amal == "chiq":
        OYINLAR.pop(sorov.from_user.id, None)
        javoblar = menyu_javobi("Admin paneldan chiqdingiz.")
    else:
        raise ValueError(f"Noma'lum admin amali: {sorov.data!r}")

    await sorov.answer()
    await tugmalarni_olib_tashlash(sorov.message)
    await javoblarni_yuborish(sorov.message, javoblar)


@router.callback_query(F.data.startswith("menyu:"))
async def menyu_tugmasi(sorov: CallbackQuery):
    foydalanuvchi_id = sorov.from_user.id
    tanlov = sorov.data.split(":", 1)[1]

    if tanlov == "blok":
        javoblar = blok_fan1_sorash(foydalanuvchi_id, oyinchi_ismi(sorov.from_user))
    elif tanlov == "son":
        javoblar = son_topishni_boshlash(foydalanuvchi_id, oyinchi_ismi(sorov.from_user))
    elif tanlov == "rekordlar":
        javoblar = rekordlar_javobi()
    else:
        raise ValueError(f"Noma'lum menyu tugmasi: {sorov.data!r}")

    await sorov.answer()
    await tugmalarni_olib_tashlash(sorov.message)
    await javoblarni_yuborish(sorov.message, javoblar)


@router.callback_query(F.data.startswith("bfan1:"))
async def bfan1_tugmasi(sorov: CallbackQuery):
    indeks = int(sorov.data.split(":", 1)[1])
    javoblar = blok_fan1_tanlandi(sorov.from_user.id, indeks)
    if javoblar is None:
        await sorov.answer()
        await tugmalarni_olib_tashlash(sorov.message)
        return
    await sorov.answer()
    await tugmalarni_olib_tashlash(sorov.message)
    await javoblarni_yuborish(sorov.message, javoblar)


@router.callback_query(F.data.startswith("bfan2:"))
async def bfan2_tugmasi(sorov: CallbackQuery):
    indeks = int(sorov.data.split(":", 1)[1])
    javoblar = blok_fan2_tanlandi(sorov.from_user.id, indeks)
    if javoblar is None:
        await sorov.answer()
        await tugmalarni_olib_tashlash(sorov.message)
        return
    await sorov.answer()
    await tugmalarni_olib_tashlash(sorov.message)
    await javoblarni_yuborish(sorov.message, javoblar)


@router.callback_query(F.data.startswith("daraja:"))
async def son_daraja_tugmasi(sorov: CallbackQuery):
    raqam = int(sorov.data.split(":", 1)[1])
    javoblar = son_daraja_tanlandi(sorov.from_user.id, raqam)

    if javoblar is None:
        # Daraja allaqachon tanlangan yoki o‘yin to‘xtatilgan
        await sorov.answer()
        await tugmalarni_olib_tashlash(sorov.message)
        return

    await sorov.answer()
    await tugmalarni_olib_tashlash(sorov.message)
    await javoblarni_yuborish(sorov.message, javoblar)


@router.callback_query(F.data.startswith("javob:"))
async def javob_tugmasi(sorov: CallbackQuery):
    _, savol_raqami, harf = sorov.data.split(":")
    javoblar = blok_javobini_qabul_qilish(sorov.from_user.id, harf, int(savol_raqami))

    if javoblar is None:
        # Eski yoki allaqachon javob berilgan savol tugmasi
        await sorov.answer()
        await tugmalarni_olib_tashlash(sorov.message)
        return

    await sorov.answer()
    await tugmalarni_olib_tashlash(sorov.message)
    await javoblarni_yuborish(sorov.message, javoblar)


@router.message(F.text)
async def matnli_xabar(xabar: Message):
    await javoblarni_yuborish(xabar, matnni_qayta_ishlash(xabar.from_user.id, xabar.text))


@router.message()
async def boshqa_xabar(xabar: Message):
    # Stiker, rasm, ovozli xabar va h.k. — yiqilmaymiz, faqat matn kerakligini aytamiz
    await xabar.answer("Men faqat matn va tugmalarni tushunaman. 🙂")


# ======================================================== ISHGA TUSHIRISH

def tokenni_oqish():
    """BOT_TOKEN ni muhit o‘zgaruvchisidan yoki .env faylidan o‘qiydi.

    Topilmasa — nima qilish kerakligini aytib, dasturni to‘xtatadi.
    """
    token = muhit_qiymatini_oqish("BOT_TOKEN")

    if not token or token == TOKEN_NAMUNASI:
        raise SystemExit(
            "✖ BOT_TOKEN topilmadi.\n"
            f"  1) {ENV_FAYLI.with_name('.env.example').name} faylidan nusxa olib, "
            f"uni {ENV_FAYLI.name} deb nomlang.\n"
            "  2) Ichiga @BotFather bergan tokenni yozing: BOT_TOKEN=123456:ABC...\n"
            "  3) Qaytadan ishga tushiring: py bot.py"
        )
    return token


def muhit_qiymatini_oqish(nomi):
    """Berilgan nomli qiymatni muhit o‘zgaruvchisidan yoki .env faylidan o‘qiydi (bo‘lmasa "")."""
    qiymat = os.environ.get(nomi, "").strip()
    if not qiymat and ENV_FAYLI.exists():
        # utf-8-sig — Bloknotda saqlangan fayl boshidagi BOM belgisini ham to‘g‘ri o‘qiydi
        for qator in ENV_FAYLI.read_text(encoding="utf-8-sig").splitlines():
            kalit, ajratgich, xom = qator.partition("=")
            if ajratgich and kalit.strip() == nomi:
                qiymat = xom.strip().strip("\"'")
    return qiymat


def admin_id_olish():
    """ADMIN_ID ni .env/muhitdan o‘qiydi. Yo‘q yoki noto‘g‘ri bo‘lsa None (admin yo‘q)."""
    xom = muhit_qiymatini_oqish("ADMIN_ID")
    if not xom:
        return None
    try:
        return int(xom)
    except ValueError:
        logger.warning("ADMIN_ID butun son bo‘lishi kerak, hozirgi qiymat noto‘g‘ri: %r", xom)
        return None


async def botni_ishga_tushirish():
    token = tokenni_oqish()
    try:
        bot = Bot(token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    except TokenValidationError:
        raise SystemExit("✖ BOT_TOKEN noto‘g‘ri ko‘rinishda. U 123456:ABC... shaklida bo‘lishi kerak.")

    dispetcher = Dispatcher()
    dispetcher.include_router(router)

    try:
        try:
            await bot.set_my_commands([
                BotCommand(command="start", description="Bosh menyu"),
                BotCommand(command="bekor", description="Joriy o‘yinni to‘xtatish"),
                BotCommand(command="myid", description="Telegram id'ingizni bilish"),
                BotCommand(command="admin", description="Admin panel (faqat admin uchun)"),
            ])
        except TelegramNetworkError:
            # Internet hali tayyor emas — bu majburiy emas, polling o‘zi qayta urinaveradi
            logger.warning("Buyruqlar menyusini o‘rnatib bo‘lmadi (internet?). Davom etamiz.")

        logger.info("Bot ishga tushdi. To‘xtatish uchun Ctrl+C bosing.")
        print("ℹ Agar botingiz javob bermasa, internetni tekshiring. Telegram cheklangan "
              "bo‘lsa, VPN yoqib qo‘ying — bot ulanish qaytishini o‘zi kutadi.")
        # Tarmoq uzilsa, aiogram polling'ni qayta urinadi (yiqilmaydi)
        await dispetcher.start_polling(bot, handle_signals=False)
    except TelegramUnauthorizedError:
        raise SystemExit("✖ Telegram tokenni qabul qilmadi. @BotFather’dan tokenni tekshiring.")
    finally:
        await bot.session.close()


def main():
    # Windows konsolida o‘zbekcha belgilar to‘g‘ri chiqishi uchun
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    global ADMIN_ID
    ADMIN_ID = admin_id_olish()
    if ADMIN_ID is None:
        logger.info("ADMIN_ID o‘rnatilmagan — admin panel o‘chiq. /myid bilan id'ni bilib, "
                    ".env ga ADMIN_ID yozsangiz yoqiladi.")

    try:
        asyncio.run(botni_ishga_tushirish())
    except KeyboardInterrupt:
        print("Bot to‘xtatildi.")


if __name__ == "__main__":
    main()
