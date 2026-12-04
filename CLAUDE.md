# 11-o‘yin — Viktorina va Son topish

Konsolda ishlaydigan Python o‘yini (Python 3.10+, tashqi kutubxonalarsiz).

## O‘yin nima qiladi

Telegram botda ikki o‘yin bor: **Blok test** va **Son topish**. Konsolda (`main.py`)
esa oddiy **Viktorina** (mavzu + daraja) va Son topish qoladi.

1. **Blok test** (BMB uslubidagi — botda "Viktorina" tugmasi o‘rnida)
   - O‘yinchi **1-fan** va **2-fan**ni o‘zi tanlaydi. Fanlar (8 ta): Matematika, Ona tili,
     O‘zbekiston tarixi, Fizika, Kimyo, Biologiya, Geografiya, Ingliz tili — hammasi
     1- va 2-fanda tanlanishi mumkin.
   - Bot avtomatik **majburiy fanlar**ni qo‘shadi: Matematika, Ona tili, O‘zbekiston tarixi.
     Majburiy fanlar har doim qo‘shiladi, shuning uchun jami **har doim 90 ta** savol bo‘ladi.
     Majburiy fan asosiy qilib tanlansa ham bir savol ikki marta chiqmaydi — shu sababli
     majburiy fanlar bankida kamida 40 tadan savol bo‘lishi shart.
   - Savollar banki: asosiy fanlar 60 tadan, majburiy fanlar 70 tadan (jami 510 ta).
     Savollar DTM dasturi mavzulari va formatiga mos original savollar; internetdagi
     DTM savollari so‘zma-so‘z ko‘chirilmaydi.
   - Har bir yangi fan boshlanganda "Siz 2-fanga o‘tdingiz" / "Majburiy fan: ..." xabari chiqadi.
   - Savollar soni: har asosiy fandan **30 ta** (jami 60), har majburiy fandan **10 ta**
     (jami 30) — hammasi **90 ta** savol.
   - Ball: 1-fan har to‘g‘ri javobga **3.1**, 2-fan **2.1**, majburiy fanlar **1.1**.
     Oxirida bo‘limlar bo‘yicha va umumiy ball hisoblanadi (eng ko‘pi 189).
   - **Savollar takrorlanmaydi:** har o‘yinchiga tushgan savollar `korilgan.json` da
     eslab qolinadi; fan bo‘yicha hammasi tugaguncha qayta chiqmaydi, keyin yangilanadi.
   - Bitta test ichida ham savol takrorlanmaydi: majburiy fan asosiy fan sifatida ham
     tanlansa, shu testda berilgan savollar keyingi bo‘limga qayta tushmaydi.
   - **Variantlar aralashtiriladi:** har safar savol berilganda A–D tartibi tasodifiy
     bo‘ladi (to‘g‘ri javob harfi moslab o‘zgaradi), `savollar.json` o‘zgarmaydi. Shu
     sababli variantlarda "A va B to‘g‘ri" kabi harfga bog‘liq javob yozilmasin.
   - Javob A–D tugmasi yoki A–D / 1–4 yozib beriladi; noto‘g‘ri variant yiqitmaydi.
   - Eng yaxshi natijalar (umumiy ball) `rekordlar.json` ning "blok_test" bo‘limiga saqlanadi.
   - Sozlamalar `oyin.py` da: `MAJBURIY_FANLAR`, `BLOK_ASOSIY_SONI`, `BLOK_MAJBURIY_SONI`,
     `BLOK_BALLAR`.

2. **Son topish**
   - Kompyuter son o‘ylaydi, o‘yinchi topadi. Har urinishdan keyin
     "kattaroq" / "kichikroq" maslahati beriladi.
   - Qiyinlik darajalari va urinishlar soni:
     | Daraja | Oraliq  | Urinishlar |
     |--------|---------|------------|
     | oson   | 1–50    | 8          |
     | o‘rta  | 1–100   | 10         |
     | qiyin  | 1–500   | 12         |
   - Son o‘rniga harf yoki oraliqdan tashqari son kiritilsa — o‘yin yiqilmaydi,
     xabar chiqadi va urinish **sarflanmaydi**.
   - Eng kam urinish bilan topganlar har daraja uchun alohida `rekordlar.json` ga saqlanadi.

Har bir rekord ro‘yxatida eng yaxshi 10 ta natija saqlanadi.

- **Konsolda:** `py main.py` (yoki `py oyin.py`) — oddiy Viktorina (mavzu + daraja) va Son topish.
- **Telegram botda:** `py bot.py` — Blok test va Son topish. Buyruqlar: `/start`, `/bekor`,
  `/myid`, `/admin`.

> Eslatma: savollar — original mashq savollari. my.uzbmb.uz dagi rasmiy imtihon savollari
> mualliflik huquqi bilan himoyalangan, shuning uchun ular kodga ko‘chirilmaydi — admin
> xohlasa ularni o‘zi `/admin` orqali kiritadi.

### Admin panel (faqat admin uchun)

- Admin — `.env` dagi `ADMIN_ID` ga yozilgan Telegram id egasi. O‘z id'ini bilish uchun
  botga `/myid` yoziladi. `ADMIN_ID` bo‘sh bo‘lsa admin panel o‘chiq bo‘ladi.
- `/admin` → tugmali menyu: **Savol qo‘shish** (mavzu → daraja → savol → A,B,C,D → to‘g‘ri
  javob, ketma-ket yozib), **Savol o‘chirish** (mavzu tanlab, raqam bilan), **Savollar soni**.
- Majburiy fanlar aynan shu nomda bo‘lishi kerak: **Matematika**, **Ona tili**,
  **O‘zbekiston tarixi**. Boshqa nomdagi fanlar blok testda asosiy fan sifatida tanlanadi.

## Fayl tuzilmasi

```
11-oyin/
├── CLAUDE.md         ← loyiha yo‘riqnomasi
├── main.py           ← konsol menyusi va o‘yinni boshlash
├── oyin.py           ← o‘yin mantiqi (umumiy qoidalar + konsol o‘yini)
├── bot.py            ← Telegram bot (aiogram 3)
├── storage.py        ← JSON faylga saqlash va o‘qish
├── savollar.json     ← viktorina savollari (mavzu + daraja bilan)
├── rekordlar.json    ← rekordlar (konsol va bot uchun umumiy)
├── korilgan.json     ← har o‘yinchi ko‘rgan savollar (takrorlanmaslik; git'ga tushmaydi)
├── requirements.txt  ← kerakli kutubxonalar (aiogram)
├── .env.example      ← token namunasi; nusxasi .env bo‘ladi
└── .env              ← BOT_TOKEN (maxfiy, hech qayerga yuborilmaydi)
```

- `main.py` faqat menyu va kiritishni boshqaradi, o‘yin qoidalarini bilmaydi.
- `oyin.py` ning birinchi qismi — umumiy qoidalar (input/print ishlatmaydi, qiymat
  qaytaradi); ikkinchi qismi — konsol o‘yini. Fayl bilan to‘g‘ridan-to‘g‘ri ishlamaydi,
  buning uchun `storage.py` funksiyalarini chaqiradi.
- `bot.py` qoidalarni o‘zi yozmaydi — `oyin.py` dagi umumiy funksiyalarni ishlatadi.
  Bot mantiqi (sinxron funksiyalar) Telegram ishlovchilaridan ajratilgan, shuning uchun
  uni tokensiz sinash mumkin. Chala o‘yinlar xotirada (`OYINLAR`) turadi.
- `storage.py` — JSON fayllar bilan ishlaydigan yagona joy.
- Token faqat `.env` yoki `BOT_TOKEN` muhit o‘zgaruvchisida turadi, kodga yozilmaydi.

### `savollar.json` formati

Har bir savolda `mavzu`, `daraja` (oson/orta/qiyin), `savol`, 4 ta `variantlar`
va `togri` (A/B/C/D) bo‘lishi shart.

```json
[
  {"mavzu": "Geografiya", "daraja": "oson", "savol": "O‘zbekiston poytaxti?", "variantlar": ["Samarqand", "Toshkent", "Buxoro", "Xiva"], "togri": "B"}
]
```

### `rekordlar.json` formati

```json
{
  "blok_test": [{"ism": "Ali", "ball": 123.4, "fan1": "Fizika", "fan2": "Ingliz tili", "sana": "2026-11-27 14:30"}],
  "viktorina": [{"ism": "Ali", "ball": 8, "jami": 10, "mavzu": "Fizika", "sana": "2026-11-26 14:30"}],
  "son_topish": {
    "oson":  [{"ism": "Vali", "urinishlar": 4, "sana": "2026-11-26 14:35"}],
    "orta":  [],
    "qiyin": []
  }
}
```

- `blok_test` — bot blok testi natijalari (umumiy ball bo‘yicha saralanadi).
- `viktorina` — konsoldagi oddiy viktorina natijalari.

## Qoidalar (AI yordamchi uchun)

1. **Izohlar o‘zbek tilida** yoziladi (kod ichidagi izohlar va docstring’lar).
2. **Funksiya nomlari tushunarli** bo‘lsin: nima qilishi nomidan ko‘rinsin
   (masalan `son_kiritishni_sorash`, `rekordlarni_oqish`), `f1`, `tekshir2` kabi nomlar emas.
3. **Xatolarni yashirmaslik**: bo‘sh `except:` yoki `except Exception: pass` yozilmaydi.
   Kutilgan xato (masalan, harf kiritilishi) foydalanuvchiga tushunarli xabar bilan
   ko‘rsatiladi. Buzilgan yoki yo‘q JSON fayl haqida aniq xabar chiqariladi — jimgina
   bo‘sh ro‘yxat bilan almashtirilmaydi.
4. Foydalanuvchi kiritgan har qanday matn o‘yinni yiqitmasligi kerak.
5. **Har o‘zgarishdan keyin nima qilinganini 3 gapda tushuntirish**: nima o‘zgardi,
   qaysi faylda, va bu nima uchun kerak.
