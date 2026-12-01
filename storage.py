"""JSON fayllarga saqlash va ulardan o‘qish.

Loyihada fayl bilan ishlaydigan yagona modul shu. Boshqa modullar
to‘g‘ridan-to‘g‘ri open() chaqirmaydi.
"""

import json
from datetime import datetime
from pathlib import Path

# Fayllar main.py qayerdan ishga tushirilishidan qat'i nazar shu papkada turadi
PAPKA = Path(__file__).resolve().parent
SAVOLLAR_FAYLI = PAPKA / "savollar.json"
REKORDLAR_FAYLI = PAPKA / "rekordlar.json"
# Har o‘yinchi ilgari ko‘rgan savollar id'lari (savollar takrorlanmasligi uchun)
KORILGAN_FAYLI = PAPKA / "korilgan.json"

# Har bir rekordlar ro‘yxatida nechta eng yaxshi natija saqlanadi
REKORDLAR_SONI = 10

# Son topish darajalarining kalitlari (rekordlar.json ichida)
DARAJA_KALITLARI = ("oson", "orta", "qiyin")


class SavollarXatosi(Exception):
    """savollar.json yo‘q, buzilgan yoki noto‘g‘ri formatda bo‘lsa ko‘tariladi."""


def bosh_rekordlar_tuzilmasi():
    """Hali birorta rekord bo‘lmaganda ishlatiladigan bo‘sh tuzilmani qaytaradi."""
    return {
        "blok_test": [],
        "viktorina": [],
        "son_topish": {kalit: [] for kalit in DARAJA_KALITLARI},
    }


def hozirgi_sana():
    """Rekordga yoziladigan sana va vaqtni matn ko‘rinishida qaytaradi."""
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- savollar

def savollarni_oqish():
    """savollar.json dan savollar ro‘yxatini o‘qiydi va tekshiradi.

    Fayl yo‘q, JSON buzilgan yoki biror savol noto‘g‘ri bo‘lsa
    SavollarXatosi ko‘tariladi — xabarda aynan nima xato ekani yoziladi.
    """
    if not SAVOLLAR_FAYLI.exists():
        raise SavollarXatosi(f"Savollar fayli topilmadi: {SAVOLLAR_FAYLI}")

    try:
        with open(SAVOLLAR_FAYLI, encoding="utf-8") as fayl:
            savollar = json.load(fayl)
    except json.JSONDecodeError as xato:
        raise SavollarXatosi(
            f"{SAVOLLAR_FAYLI.name} buzilgan: {xato.lineno}-qator, "
            f"{xato.colno}-ustun ({xato.msg})"
        ) from xato

    if not isinstance(savollar, list) or not savollar:
        raise SavollarXatosi(f"{SAVOLLAR_FAYLI.name} ichida savollar ro‘yxati bo‘lishi kerak.")

    for tartib, savol in enumerate(savollar, start=1):
        savol_formatini_tekshirish(savol, tartib)

    return savollar


def savol_formatini_tekshirish(savol, tartib):
    """Bitta savolda savol matni, 4 ta variant va to‘g‘ri javob harfi borligini tekshiradi."""
    if not isinstance(savol, dict):
        raise SavollarXatosi(f"{tartib}-savol obyekt ({{...}}) bo‘lishi kerak.")

    if not isinstance(savol.get("mavzu"), str) or not savol["mavzu"].strip():
        raise SavollarXatosi(f"{tartib}-savolda \"mavzu\" (masalan, \"Fizika\") yo‘q.")

    if not isinstance(savol.get("savol"), str) or not savol["savol"].strip():
        raise SavollarXatosi(f"{tartib}-savolda \"savol\" matni yo‘q.")

    variantlar = savol.get("variantlar")
    if not isinstance(variantlar, list) or len(variantlar) != 4:
        raise SavollarXatosi(f"{tartib}-savolda aynan 4 ta \"variantlar\" bo‘lishi kerak.")

    togri = savol.get("togri")
    if not isinstance(togri, str) or togri.strip().upper() not in ("A", "B", "C", "D"):
        raise SavollarXatosi(f"{tartib}-savolda \"togri\" A, B, C yoki D bo‘lishi kerak.")

    daraja = savol.get("daraja")
    if not isinstance(daraja, str) or daraja.strip().lower() not in DARAJA_KALITLARI:
        raise SavollarXatosi(f"{tartib}-savolda \"daraja\" oson, orta yoki qiyin bo‘lishi kerak.")


def savollarni_saqlash(savollar):
    """Savollar ro‘yxatini savollar.json ga xavfsiz (vaqtinchalik fayl orqali) yozadi."""
    vaqtinchalik = SAVOLLAR_FAYLI.with_suffix(".json.tmp")
    with open(vaqtinchalik, "w", encoding="utf-8") as fayl:
        json.dump(savollar, fayl, ensure_ascii=False, indent=2)
    vaqtinchalik.replace(SAVOLLAR_FAYLI)


def savol_qoshish(savol):
    """Yangi savolni tekshirib, savollar.json oxiriga qo‘shadi va jami sonni qaytaradi.

    Savol noto‘g‘ri bo‘lsa SavollarXatosi ko‘tariladi (fayl o‘zgarmaydi).
    """
    savol_formatini_tekshirish(savol, "yangi")
    savollar = savollarni_oqish()
    savollar.append(savol)
    savollarni_saqlash(savollar)
    return len(savollar)


def savol_ochirish(indeks):
    """Berilgan tartibdagi (0 dan boshlab) savolni o‘chiradi va o‘chirilganini qaytaradi.

    indeks chegaradan tashqarida bo‘lsa — None (hech narsa o‘chmaydi).
    """
    savollar = savollarni_oqish()
    if not 0 <= indeks < len(savollar):
        return None
    ochirilgan = savollar.pop(indeks)
    savollarni_saqlash(savollar)
    return ochirilgan


# --------------------------------------------------------------- rekordlar

def rekordlarni_oqish():
    """rekordlar.json ni o‘qiydi.

    - Fayl yo‘q yoki bo‘sh bo‘lsa — bo‘sh tuzilma qaytariladi (bu xato emas,
      birinchi o‘yin).
    - Fayl buzilgan bo‘lsa — u yashirilmaydi: eski fayl "rekordlar.buzilgan.json"
      nomi bilan saqlab qo‘yiladi, ekranga ogohlantirish chiqadi va bo‘sh tuzilma
      bilan davom etiladi. Shunda eski ma'lumot yo‘qolmaydi.
    """
    if not REKORDLAR_FAYLI.exists() or REKORDLAR_FAYLI.stat().st_size == 0:
        return bosh_rekordlar_tuzilmasi()

    try:
        with open(REKORDLAR_FAYLI, encoding="utf-8") as fayl:
            rekordlar = json.load(fayl)
    except json.JSONDecodeError as xato:
        buzilgan_fayl_haqida_ogohlantirish(f"{xato.lineno}-qator: {xato.msg}")
        return bosh_rekordlar_tuzilmasi()

    if not isinstance(rekordlar, dict):
        buzilgan_fayl_haqida_ogohlantirish(
            f"ichida obyekt {{...}} kutilgan, {type(rekordlar).__name__} topildi"
        )
        return bosh_rekordlar_tuzilmasi()

    return rekordlar_tuzilmasini_toldirish(rekordlar)


def buzilgan_fayl_haqida_ogohlantirish(sabab):
    """Buzilgan rekordlar faylini zaxiraga ko‘chiradi va ekranga sababini chiqaradi."""
    zaxira = REKORDLAR_FAYLI.with_name("rekordlar.buzilgan.json")
    REKORDLAR_FAYLI.replace(zaxira)
    print(
        f"\n⚠ OGOHLANTIRISH: {REKORDLAR_FAYLI.name} buzilgan ({sabab}).\n"
        f"  Eski fayl {zaxira.name} nomi bilan saqlandi, rekordlar noldan boshlanadi.\n"
    )


def rekordlar_tuzilmasini_toldirish(rekordlar):
    """Fayldagi ma'lumotda yetishmayotgan bo‘limlarni bo‘sh ro‘yxat bilan to‘ldiradi.

    Masalan, eski versiyada "qiyin" darajasi bo‘lmagan bo‘lsa ham dastur yiqilmaydi.
    """
    tuzilma = bosh_rekordlar_tuzilmasi()
    if isinstance(rekordlar.get("blok_test"), list):
        tuzilma["blok_test"] = rekordlar["blok_test"]
    if isinstance(rekordlar.get("viktorina"), list):
        tuzilma["viktorina"] = rekordlar["viktorina"]

    son_topish = rekordlar.get("son_topish", {})
    if isinstance(son_topish, dict):
        for kalit in DARAJA_KALITLARI:
            if isinstance(son_topish.get(kalit), list):
                tuzilma["son_topish"][kalit] = son_topish[kalit]

    return tuzilma


def rekordlarni_saqlash(rekordlar):
    """Rekordlarni rekordlar.json ga yozadi.

    Avval vaqtinchalik faylga yoziladi, keyin almashtiriladi — yozish o‘rtasida
    dastur to‘xtasa ham asosiy fayl buzilmaydi.
    """
    vaqtinchalik = REKORDLAR_FAYLI.with_suffix(".json.tmp")
    with open(vaqtinchalik, "w", encoding="utf-8") as fayl:
        json.dump(rekordlar, fayl, ensure_ascii=False, indent=2)
    vaqtinchalik.replace(REKORDLAR_FAYLI)


def viktorina_natijasini_qoshish(ism, ball, jami, mavzu="Barchasi"):
    """Viktorina natijasini qo‘shadi (ko‘p ball — yuqorida) va o‘rnini qaytaradi.

    mavzu — qaysi mavzuda o‘ynalgani; rekordda ko‘rsatish uchun saqlanadi.
    Natija eng yaxshi 10 talikka kirmasa None qaytariladi.
    """
    rekordlar = rekordlarni_oqish()
    yangi = {"ism": ism, "ball": ball, "jami": jami, "mavzu": mavzu, "sana": hozirgi_sana()}
    royxat = rekordlar["viktorina"] + [yangi]
    # Ball teng bo‘lsa, avvalroq erishgan yuqorida qoladi (sort barqaror)
    royxat.sort(key=lambda natija: natija["ball"], reverse=True)
    rekordlar["viktorina"] = royxat[:REKORDLAR_SONI]
    rekordlarni_saqlash(rekordlar)
    return orinni_topish(rekordlar["viktorina"], yangi)


def blok_natijasini_qoshish(ism, ball, fan1, fan2):
    """Blok test natijasini qo‘shadi (ko‘p ball — yuqorida) va o‘rnini qaytaradi.

    Natija eng yaxshi 10 talikka kirmasa None qaytariladi.
    """
    rekordlar = rekordlarni_oqish()
    yangi = {"ism": ism, "ball": ball, "fan1": fan1, "fan2": fan2, "sana": hozirgi_sana()}
    royxat = rekordlar["blok_test"] + [yangi]
    royxat.sort(key=lambda natija: natija["ball"], reverse=True)
    rekordlar["blok_test"] = royxat[:REKORDLAR_SONI]
    rekordlarni_saqlash(rekordlar)
    return orinni_topish(rekordlar["blok_test"], yangi)


def son_topish_natijasini_qoshish(daraja_kaliti, ism, urinishlar):
    """Son topish natijasini qo‘shadi (kam urinish — yuqorida) va o‘rnini qaytaradi.

    Natija eng yaxshi 10 talikka kirmasa None qaytariladi.
    """
    if daraja_kaliti not in DARAJA_KALITLARI:
        raise ValueError(f"Noma'lum daraja: {daraja_kaliti!r}")

    rekordlar = rekordlarni_oqish()
    yangi = {"ism": ism, "urinishlar": urinishlar, "sana": hozirgi_sana()}
    royxat = rekordlar["son_topish"][daraja_kaliti] + [yangi]
    royxat.sort(key=lambda natija: natija["urinishlar"])
    rekordlar["son_topish"][daraja_kaliti] = royxat[:REKORDLAR_SONI]
    rekordlarni_saqlash(rekordlar)
    return orinni_topish(rekordlar["son_topish"][daraja_kaliti], yangi)


def orinni_topish(royxat, natija):
    """Natija ro‘yxatda nechanchi o‘rinda turganini (1 dan) qaytaradi, yo‘q bo‘lsa None."""
    for orin, element in enumerate(royxat, start=1):
        if element is natija:
            return orin
    return None


# ------------------------------------------------------ ko‘rilgan savollar

def korilgan_oqish(oyinchi_kaliti):
    """Berilgan o‘yinchi ilgari ko‘rgan savollar id'lari to‘plamini (set) qaytaradi."""
    hammasi = korilgan_royxatini_oqish()
    return set(hammasi.get(oyinchi_kaliti, []))


def korilgan_qoshish(oyinchi_kaliti, yangi_idlar):
    """O‘yinchining ko‘rilgan savollar ro‘yxatiga yangi id'larni qo‘shib saqlaydi."""
    hammasi = korilgan_royxatini_oqish()
    mavjud = set(hammasi.get(oyinchi_kaliti, []))
    mavjud.update(yangi_idlar)
    hammasi[oyinchi_kaliti] = sorted(mavjud)
    korilgan_royxatini_saqlash(hammasi)


def korilgan_olib_tashlash(oyinchi_kaliti, idlar):
    """O‘yinchining ko‘rilganlar ro‘yxatidan berilgan id'larni o‘chiradi (yangi aylanish).

    Barcha savollar ko‘rib bo‘linganda shu orqali "noldan" boshlanadi.
    """
    hammasi = korilgan_royxatini_oqish()
    mavjud = set(hammasi.get(oyinchi_kaliti, []))
    mavjud.difference_update(idlar)
    hammasi[oyinchi_kaliti] = sorted(mavjud)
    korilgan_royxatini_saqlash(hammasi)


def korilgan_royxatini_oqish():
    """korilgan.json dagi {o‘yinchi: [id'lar]} lug‘atini o‘qiydi.

    Fayl yo‘q yoki bo‘sh bo‘lsa — bo‘sh lug‘at (bu xato emas). Buzilgan bo‘lsa —
    yashirilmaydi: eski fayl zaxiraga ko‘chiriladi, ogohlantirish chiqadi va
    bo‘sh lug‘atdan davom etiladi.
    """
    if not KORILGAN_FAYLI.exists() or KORILGAN_FAYLI.stat().st_size == 0:
        return {}

    try:
        with open(KORILGAN_FAYLI, encoding="utf-8") as fayl:
            malumot = json.load(fayl)
    except json.JSONDecodeError as xato:
        zaxira = KORILGAN_FAYLI.with_name("korilgan.buzilgan.json")
        KORILGAN_FAYLI.replace(zaxira)
        print(
            f"\n⚠ OGOHLANTIRISH: {KORILGAN_FAYLI.name} buzilgan ({xato.lineno}-qator: {xato.msg}).\n"
            f"  Eski fayl {zaxira.name} ga saqlandi, ko‘rilganlar ro‘yxati noldan boshlanadi.\n"
        )
        return {}

    if not isinstance(malumot, dict):
        return {}
    return malumot


def korilgan_royxatini_saqlash(malumot):
    """Ko‘rilganlar lug‘atini korilgan.json ga xavfsiz (vaqtinchalik fayl orqali) yozadi."""
    vaqtinchalik = KORILGAN_FAYLI.with_suffix(".json.tmp")
    with open(vaqtinchalik, "w", encoding="utf-8") as fayl:
        json.dump(malumot, fayl, ensure_ascii=False, indent=2)
    vaqtinchalik.replace(KORILGAN_FAYLI)
