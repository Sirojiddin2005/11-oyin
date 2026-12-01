"""O‘yinni ishga tushirish va bosh menyu.

Ishga tushirish:  python main.py
"""

import sys

import oyin

MENYU_MATNI = """
========== BOSH MENYU ==========
  1. Viktorina
  2. Son topish
  3. Rekordlar
  4. Ismni o‘zgartirish
  0. Chiqish
================================"""


def konsolni_sozlash():
    """Windows konsolida o‘zbekcha belgilar (o‘, g‘) xatosiz chiqishi uchun UTF-8 ni yoqadi."""
    for oqim in (sys.stdout, sys.stdin):
        if hasattr(oqim, "reconfigure"):
            oqim.reconfigure(encoding="utf-8")


def bosh_menyu():
    """Menyuni ko‘rsatadi va tanlangan o‘yinni boshlaydi, 0 tanlanguncha davom etadi."""
    print("Xush kelibsiz! Viktorina va Son topish o‘yini.")
    ism = oyin.ism_kiritishni_sorash()

    while True:
        print(MENYU_MATNI)
        print(f"O‘yinchi: {ism}")
        tanlov = oyin.butun_son_kiritishni_sorash("Tanlovingiz: ", 0, 4)

        if tanlov == 1:
            oyin.viktorina_oynash(ism)
        elif tanlov == 2:
            oyin.son_topish_oynash(ism)
        elif tanlov == 3:
            oyin.rekordlarni_korsatish()
        elif tanlov == 4:
            ism = oyin.ism_kiritishni_sorash()
        elif tanlov == 0:
            print("Xayr! Yana o‘ynashga keling.")
            return


def main():
    konsolni_sozlash()
    try:
        bosh_menyu()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C yoki kiritish oqimi tugashi — xato emas, o‘yinchi chiqib ketdi.
        # Bu yerda faqat shu ikki holat ushlanadi, boshqa xatolar to‘liq ko‘rsatiladi.
        print("\n\nO‘yin to‘xtatildi. Xayr!")


if __name__ == "__main__":
    main()
