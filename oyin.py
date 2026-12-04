"""O‘yin mantiqi: viktorina, son topish va rekordlar.

Fayl ikki qismdan iborat:
  1. Umumiy qoidalar — input()/print() ishlatmaydi, faqat qiymat qaytaradi.
     Ularni konsol o‘yini ham, Telegram bot (bot.py) ham ishlatadi.
  2. Konsol o‘yini — umumiy qoidalarni terminal orqali o‘ynatadi.

Bu modul fayllar bilan to‘g‘ridan-to‘g‘ri ishlamaydi — buning uchun storage.py dan foydalanadi.
"""

import hashlib
import random

import storage

# Bir viktorina o‘yinida beriladigan savollar soni (faylda kamroq bo‘lsa — hammasi)
VIKTORINA_SAVOLLAR_SONI = 10

VARIANT_HARFLARI = ("A", "B", "C", "D")

# Viktorinada "hamma mavzudan aralash" degani uchun maxsus tanlov nomi
BARCHA_MAVZULAR = "Barchasi"

# Viktorina qiyinlik darajalari (savoldagi "daraja" qiymatlari) va ularning nomlari
QIYINLIK_DARAJALARI = ("oson", "orta", "qiyin")
QIYINLIK_NOMLARI = {"oson": "Oson", "orta": "O‘rta", "qiyin": "Qiyin"}
BARCHA_DARAJALAR = "Barchasi"

# Son topish qiyinlik darajalari: menyu raqami -> sozlamalar
DARAJALAR = {
    1: {"kalit": "oson", "nomi": "Oson", "eng_katta": 50, "urinishlar": 8},
    2: {"kalit": "orta", "nomi": "O‘rta", "eng_katta": 100, "urinishlar": 10},
    3: {"kalit": "qiyin", "nomi": "Qiyin", "eng_katta": 500, "urinishlar": 12},
}

# Taxmin natijasiga qarab beriladigan maslahatlar
MASLAHATLAR = {
    "kattaroq": "↑ Mening sonim kattaroq.",
    "kichikroq": "↓ Mening sonim kichikroq.",
}

# ------------------------------------------------ Blok test (BMB uslubidagi)
# Har bir blok testga avtomatik qo‘shiladigan majburiy fanlar
MAJBURIY_FANLAR = ("Matematika", "Ona tili", "O‘zbekiston tarixi")
BLOK_ASOSIY_SONI = 30       # 1- va 2-fandan nechtadan savol beriladi
BLOK_MAJBURIY_SONI = 10     # har bir majburiy fandan nechta savol beriladi
# Har to‘g‘ri javobga beriladigan ball (bo‘lim bo‘yicha)
BLOK_BALLAR = {"asosiy1": 3.1, "asosiy2": 2.1, "majburiy": 1.1}


# =================================================== 1. UMUMIY QOIDALAR

def butun_songa_aylantirish(matn, eng_kichik, eng_katta):
    """Kiritilgan matnni [eng_kichik, eng_katta] oralig‘idagi butun songa aylantiradi.

    (son, None) yoki xato bo‘lsa (None, xato_xabari) qaytaradi — hech qachon yiqilmaydi.
    """
    matn = matn.strip()

    if not matn:
        return None, "Hech narsa kiritilmadi. Son yozing."

    try:
        son = int(matn)
    except ValueError:
        return None, f"\"{matn}\" — son emas. Iltimos, faqat raqam kiriting."

    if not eng_kichik <= son <= eng_katta:
        return None, f"Son {eng_kichik} dan {eng_katta} gacha bo‘lishi kerak."

    return son, None


def variantni_aniqlash(matn):
    """A/B/C/D harfini yoki 1–4 raqamini tanib, katta harfni qaytaradi.

    (harf, None) yoki noto‘g‘ri variant bo‘lsa (None, xato_xabari) qaytaradi.
    """
    kiritilgan = matn.strip()
    katta = kiritilgan.upper()

    if katta in VARIANT_HARFLARI:
        return katta, None

    raqamdan_harfga = {str(tartib): harf for tartib, harf in enumerate(VARIANT_HARFLARI, start=1)}
    if katta in raqamdan_harfga:
        return raqamdan_harfga[katta], None

    if not kiritilgan:
        return None, "Hech narsa kiritilmadi. A, B, C yoki D ni tanlang."
    return None, f"\"{kiritilgan}\" degan variant yo‘q. A, B, C yoki D (yoki 1–4) kiriting."


def mavzular_royxati():
    """Savollardagi mavzularni qaytaradi: birinchi o‘rinda "Barchasi", keyin alifbo tartibida.

    savollar.json bilan muammo bo‘lsa storage.SavollarXatosi ko‘tariladi.
    """
    savollar = storage.savollarni_oqish()
    mavzular = sorted({savol["mavzu"] for savol in savollar})
    return [BARCHA_MAVZULAR] + mavzular


def darajalar_royxati():
    """Viktorina daraja tanlovlari: ["Barchasi", "oson", "orta", "qiyin"]."""
    return [BARCHA_DARAJALAR] + list(QIYINLIK_DARAJALARI)


def daraja_nomi(daraja):
    """Daraja kalitidan ko‘rsatiladigan nomni qaytaradi (Barchasi/Oson/O‘rta/Qiyin)."""
    if daraja == BARCHA_DARAJALAR:
        return BARCHA_DARAJALAR
    return QIYINLIK_NOMLARI.get(daraja, daraja)


def savol_id(savol):
    """Savolga uning matnidan barqaror id beradi (takrorlanmaslikni kuzatish uchun).

    Bir xil savol har doim bir xil id oladi, bot qayta ishga tushsa ham.
    """
    matn = savol["savol"].strip()
    return hashlib.md5(matn.encode("utf-8")).hexdigest()[:10]


def viktorina_savollarini_tayyorlash(mavzu=BARCHA_MAVZULAR, daraja=BARCHA_DARAJALAR, kalit=None):
    """Tanlangan mavzu va daraja bo‘yicha savollarni tayyorlaydi.

    - mavzu/daraja "Barchasi" bo‘lsa — o‘sha bo‘yicha cheklanmaydi.
    - kalit berilsa (masalan, foydalanuvchi id'si yoki ismi) — o‘sha o‘yinchiga ilgari
      tushgan savollar takrorlanmaydi; shu to‘plam tuganda yangilanadi.
    savollar.json bilan muammo bo‘lsa storage.SavollarXatosi ko‘tariladi.
    """
    savollar = storage.savollarni_oqish()
    if mavzu != BARCHA_MAVZULAR:
        savollar = [savol for savol in savollar if savol["mavzu"] == mavzu]
    if daraja != BARCHA_DARAJALAR:
        savollar = [savol for savol in savollar if savol["daraja"] == daraja]

    return _tanlov(savollar, VIKTORINA_SAVOLLAR_SONI, kalit)


def variantlarni_aralashtirish(savol):
    """Savolning variantlari tartibini aralashtirib, yangi nusxasini qaytaradi.

    To‘g‘ri javob harfi ham yangi o‘ringa moslab o‘zgartiriladi. Asl savol (va
    savollar.json) o‘zgarmaydi. Shu tufayli to‘g‘ri javob har safar boshqa harfda
    chiqadi va "hammasiga A bosish" bilan ball yig‘ib bo‘lmaydi.
    """
    togri_indeks = VARIANT_HARFLARI.index(savol["togri"].strip().upper())
    # tartib[yangi_orin] = eski_orin
    tartib = list(range(len(savol["variantlar"])))
    random.shuffle(tartib)
    yangi_variantlar = [savol["variantlar"][eski] for eski in tartib]
    yangi_togri = VARIANT_HARFLARI[tartib.index(togri_indeks)]
    return {**savol, "variantlar": yangi_variantlar, "togri": yangi_togri}


def _tanlov(pool, soni, kalit, band_idlar=frozenset()):
    """pool'dan `soni` ta savol tanlaydi (variantlari aralashtirilgan holda).

    - band_idlar — shu testda allaqachon berilgan savollar id'lari; ular qayta
      tanlanmaydi (masalan, majburiy fan asosiy fan sifatida ham tanlanganda).
    - kalit berilsa — avval o‘sha o‘yinchi ilgari ko‘rmagan savollar olinadi;
      ular yetmasa, yetishmagani boshqalaridan to‘ldiriladi va shu pool bo‘yicha
      "ko‘rilgan" belgisi yangilanadi (noldan boshlanadi).
    """
    pool = [savol for savol in pool if savol_id(savol) not in band_idlar]
    kerak = min(soni, len(pool))
    if kerak == 0:
        return []

    if kalit is None:
        nusxa = list(pool)
        random.shuffle(nusxa)
        return [variantlarni_aralashtirish(savol) for savol in nusxa[:kerak]]

    korilgan = storage.korilgan_oqish(kalit)
    korilmagan = [savol for savol in pool if savol_id(savol) not in korilgan]
    random.shuffle(korilmagan)

    if len(korilmagan) >= kerak:
        tanlangan = korilmagan[:kerak]
    else:
        # Ko‘rilmaganlar yetmadi: hammasini olamiz, qolganini ko‘rilganlardan to‘ldiramiz
        korilganlar = [savol for savol in pool if savol_id(savol) in korilgan]
        random.shuffle(korilganlar)
        tanlangan = korilmagan + korilganlar[:kerak - len(korilmagan)]
        # Bu pool bo‘yicha aylanish tugadi — yangilaymiz (noldan boshlanadi)
        storage.korilgan_olib_tashlash(kalit, [savol_id(savol) for savol in pool])

    storage.korilgan_qoshish(kalit, [savol_id(savol) for savol in tanlangan])
    return [variantlarni_aralashtirish(savol) for savol in tanlangan]


# ------------------------------------------------ blok test yordamchilari

def asosiy_fanlar_royxati():
    """Blok testda 1/2-fan sifatida tanlanadigan BARCHA fanlar (alifbo tartibida).

    Majburiy fanlar (Matematika, Ona tili, O‘zbekiston tarixi) ham asosiy fan sifatida
    tanlanishi mumkin — shu sababli ular ham ro‘yxatda chiqadi.
    """
    savollar = storage.savollarni_oqish()
    return sorted({s["mavzu"] for s in savollar})


def blok_test_tuzish(birinchi_fan, ikkinchi_fan, kalit=None):
    """BMB uslubidagi blok test savollarini bo‘limlarga ajratib tayyorlaydi.

    Har doim 3 ta majburiy fan qo‘shiladi, shuning uchun jami 90 savol bo‘ladi
    (asosiy fanlardan 30 tadan, majburiylardan 10 tadan). Majburiy fan asosiy qilib
    tanlangan bo‘lsa ham bir savol ikki marta chiqmaydi (kalit orqali) — shuning uchun
    majburiy fanlar bankida kamida 40 tadan savol bo‘lishi kerak.
    Qaytaradi: har biri {"savol", "bolim", "fan"} bo‘lgan ro‘yxat.
    """
    savollar = storage.savollarni_oqish()
    rejalar = [(birinchi_fan, "asosiy1", BLOK_ASOSIY_SONI),
               (ikkinchi_fan, "asosiy2", BLOK_ASOSIY_SONI)]
    rejalar += [(fan, "majburiy", BLOK_MAJBURIY_SONI) for fan in MAJBURIY_FANLAR]

    test = []
    # Shu testga allaqachon tushgan savollar — keyingi bo‘limlarda qayta chiqmasligi uchun
    berilgan_idlar = set()
    for fan, bolim, soni in rejalar:
        pool = [s for s in savollar if s["mavzu"] == fan]
        for savol in _tanlov(pool, soni, kalit, berilgan_idlar):
            berilgan_idlar.add(savol_id(savol))
            test.append({"savol": savol, "bolim": bolim, "fan": fan})
    return test


def blok_umumiy_ball(toplangan):
    """Bo‘limlar bo‘yicha to‘g‘ri javoblar sonidan umumiy ballni hisoblaydi.

    toplangan — {"asosiy1": n, "asosiy2": n, "majburiy": n} ko‘rinishida.
    """
    ball = sum(toplangan[bolim] * BLOK_BALLAR[bolim] for bolim in BLOK_BALLAR)
    return round(ball, 1)


def statistika_matni():
    """Savollar bankining mavzu va daraja bo‘yicha sonini matn qilib qaytaradi (admin uchun)."""
    savollar = storage.savollarni_oqish()
    qatorlar = [f"Jami savollar: {len(savollar)}", ""]
    for mavzu in sorted({savol["mavzu"] for savol in savollar}):
        bolim = [savol for savol in savollar if savol["mavzu"] == mavzu]
        bosqichlar = ", ".join(
            f"{daraja_nomi(d)}: {sum(1 for s in bolim if s['daraja'] == d)}"
            for d in QIYINLIK_DARAJALARI
        )
        qatorlar.append(f"{mavzu} — {len(bolim)} ta ({bosqichlar})")
    return "\n".join(qatorlar)


def javob_togrimi(savol, harf):
    """Tanlangan harf savolning to‘g‘ri javobiga mos kelsa True qaytaradi."""
    return harf == savol["togri"].strip().upper()


def togri_javob_matni(savol):
    """To‘g‘ri javobni "C) 12" ko‘rinishida qaytaradi."""
    togri_harf = savol["togri"].strip().upper()
    togri_variant = savol["variantlar"][VARIANT_HARFLARI.index(togri_harf)]
    return f"{togri_harf}) {togri_variant}"


def taxminni_baholash(taxmin, yashirin_son):
    """Taxminni yashirin son bilan solishtiradi: "topildi", "kattaroq" yoki "kichikroq"."""
    if taxmin == yashirin_son:
        return "topildi"
    if taxmin < yashirin_son:
        return "kattaroq"
    return "kichikroq"


def rekord_orni_matni(orin):
    """Natija rekordlar jadvalida nechanchi o‘ringa tushganini matn qilib qaytaradi."""
    if orin is None:
        return f"Bu safar eng yaxshi {storage.REKORDLAR_SONI} talikka kira olmadingiz."
    if orin == 1:
        return "🏆 Yangi rekord! Siz 1-o‘rindasiz."
    return f"Rekordlar jadvalida {orin}-o‘rindasiz."


def rekordlar_matni():
    """Barcha rekordlar jadvallarini bitta matn qilib qaytaradi."""
    rekordlar = storage.rekordlarni_oqish()
    qatorlar = ["=== BLOK TEST — eng ko‘p ball ==="]

    blok = rekordlar.get("blok_test", [])
    if not blok:
        qatorlar.append("  Hali natija yo‘q.")
    for orin, natija in enumerate(blok, start=1):
        fanlar = f"{natija.get('fan1', '?')} + {natija.get('fan2', '?')}"
        qatorlar.append(f"  {orin:2}. {natija['ism']:16} {natija['ball']:6} ball  "
                        f"{fanlar:22} {natija['sana']}")

    qatorlar.append("")
    qatorlar.append("=== VIKTORINA (oddiy) — eng ko‘p ball ===")
    if not rekordlar["viktorina"]:
        qatorlar.append("  Hali natija yo‘q.")
    for orin, natija in enumerate(rekordlar["viktorina"], start=1):
        mavzu = natija.get("mavzu", BARCHA_MAVZULAR)
        qatorlar.append(f"  {orin:2}. {natija['ism']:16} {natija['ball']:2}/{natija['jami']:<2} "
                        f"{mavzu:12} {natija['sana']}")

    qatorlar.append("")
    qatorlar.append("=== SON TOPISH — eng kam urinish ===")
    for daraja in DARAJALAR.values():
        royxat = rekordlar["son_topish"][daraja["kalit"]]
        qatorlar.append(f"\n  {daraja['nomi']} (1–{daraja['eng_katta']}):")
        if not royxat:
            qatorlar.append("    Hali natija yo‘q.")
        for orin, natija in enumerate(royxat, start=1):
            qatorlar.append(f"    {orin:2}. {natija['ism']:20} {natija['urinishlar']:3} urinish   "
                            f"{natija['sana']}")

    return "\n".join(qatorlar)


# ===================================================== 2. KONSOL O‘YINI

def butun_son_kiritishni_sorash(xabar, eng_kichik, eng_katta):
    """Terminaldan to‘g‘ri butun son kiritilguncha so‘raydi."""
    while True:
        son, xato = butun_songa_aylantirish(input(xabar), eng_kichik, eng_katta)
        if xato is None:
            return son
        print(f"  {xato}")


def variant_kiritishni_sorash(xabar):
    """Terminaldan to‘g‘ri variant (A–D yoki 1–4) kiritilguncha so‘raydi."""
    while True:
        harf, xato = variantni_aniqlash(input(xabar))
        if xato is None:
            return harf
        print(f"  {xato}")


def ism_kiritishni_sorash():
    """O‘yinchi ismini so‘raydi: bo‘sh bo‘lmasin va 20 belgidan oshmasin."""
    while True:
        ism = input("Ismingizni kiriting: ").strip()
        if not ism:
            print("  Ism bo‘sh bo‘lmasligi kerak.")
        elif len(ism) > 20:
            print("  Ism 20 belgidan oshmasin.")
        else:
            return ism


def mavzu_tanlash():
    """Viktorina uchun mavzuni tanlatadi va tanlangan mavzu nomini qaytaradi."""
    mavzular = mavzular_royxati()
    print("\nMavzuni tanlang:")
    for raqam, mavzu in enumerate(mavzular, start=1):
        print(f"  {raqam}. {mavzu}")
    raqam = butun_son_kiritishni_sorash("Tanlov: ", 1, len(mavzular))
    return mavzular[raqam - 1]


def daraja_tanlash_viktorina():
    """Viktorina uchun qiyinlik darajasini tanlatadi va kalitini qaytaradi."""
    darajalar = darajalar_royxati()
    print("\nQiyinlik darajasini tanlang:")
    for raqam, daraja in enumerate(darajalar, start=1):
        print(f"  {raqam}. {daraja_nomi(daraja)}")
    raqam = butun_son_kiritishni_sorash("Tanlov: ", 1, len(darajalar))
    return darajalar[raqam - 1]


def viktorina_oynash(ism):
    """Viktorina: mavzu va daraja tanlatadi, savol beradi, ball hisoblaydi, rekordga yozadi."""
    try:
        mavzu = mavzu_tanlash()
        daraja = daraja_tanlash_viktorina()
        savollar = viktorina_savollarini_tayyorlash(mavzu, daraja, kalit=f"konsol:{ism}")
    except storage.SavollarXatosi as xato:
        print(f"\n✖ Viktorinani boshlab bo‘lmadi: {xato}")
        return

    if not savollar:
        print(f"\n'{mavzu}' · '{daraja_nomi(daraja)}' bo‘yicha savol topilmadi.")
        return

    jami = len(savollar)
    ball = 0
    print(f"\n=== VIKTORINA ({mavzu} · {daraja_nomi(daraja)}): "
          f"{jami} ta savol, har to‘g‘ri javob — 1 ball ===")

    for tartib, savol in enumerate(savollar, start=1):
        print(f"\n{tartib}/{jami}. {savol['savol']}")
        for harf, variant in zip(VARIANT_HARFLARI, savol["variantlar"]):
            print(f"   {harf}) {variant}")

        javob = variant_kiritishni_sorash("Javobingiz: ")
        if javob_togrimi(savol, javob):
            ball += 1
            print("  ✔ To‘g‘ri! +1 ball")
        else:
            print(f"  ✖ Noto‘g‘ri. To‘g‘ri javob: {togri_javob_matni(savol)}")

    print(f"\nNatija: {jami} tadan {ball} ta to‘g‘ri — {ball} ball.")
    orin = storage.viktorina_natijasini_qoshish(ism, ball, jami, mavzu)
    print(f"  {rekord_orni_matni(orin)}")


def daraja_tanlash():
    """Qiyinlik darajasini tanlatadi va uning sozlamalarini qaytaradi."""
    print("\nQiyinlik darajasini tanlang:")
    for raqam, daraja in DARAJALAR.items():
        print(f"  {raqam}. {daraja['nomi']:6} (1–{daraja['eng_katta']}, "
              f"{daraja['urinishlar']} ta urinish)")
    raqam = butun_son_kiritishni_sorash("Tanlov: ", 1, len(DARAJALAR))
    return DARAJALAR[raqam]


def son_topish_oynash(ism, yashirin_son=None):
    """Son topish o‘yini. Topilsa, urinishlar soni rekordga yoziladi.

    yashirin_son — faqat sinov uchun; odatda None va son tasodifiy tanlanadi.
    """
    daraja = daraja_tanlash()
    eng_katta = daraja["eng_katta"]
    urinishlar_chegarasi = daraja["urinishlar"]

    if yashirin_son is None:
        yashirin_son = random.randint(1, eng_katta)

    print(f"\n=== SON TOPISH ({daraja['nomi']}): men 1 dan {eng_katta} gacha son o‘yladim. ===")
    print(f"Sizda {urinishlar_chegarasi} ta urinish bor.")

    for urinish in range(1, urinishlar_chegarasi + 1):
        qolgan = urinishlar_chegarasi - urinish + 1
        taxmin = butun_son_kiritishni_sorash(
            f"\n[{urinish}-urinish, qoldi: {qolgan}] Taxminingiz: ", 1, eng_katta
        )
        natija = taxminni_baholash(taxmin, yashirin_son)

        if natija == "topildi":
            print(f"  🎉 Topdingiz! Son {yashirin_son} edi. Urinishlar: {urinish}.")
            orin = storage.son_topish_natijasini_qoshish(daraja["kalit"], ism, urinish)
            print(f"  {rekord_orni_matni(orin)}")
            return

        print(f"  {MASLAHATLAR[natija]}")

    print(f"\n  Urinishlar tugadi. Men {yashirin_son} sonini o‘ylagan edim.")


def rekordlarni_korsatish():
    """Barcha rekordlar jadvallarini terminalga chiqaradi."""
    print()
    print(rekordlar_matni())


if __name__ == "__main__":
    # "py oyin.py" deb ishga tushirilsa ham o‘yin boshlansin — menyu main.py da
    import main

    main.main()
