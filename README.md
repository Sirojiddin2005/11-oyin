# 11-o‘yin — Blok test va Son topish

Python'da yozilgan o‘yinlar: **Telegram bot** (Blok test va Son topish) va **konsol versiyasi**
(Viktorina va Son topish).

## O‘yinlar

### 📝 Blok test (Telegram bot)

DTM/BMB uslubidagi test.

- O‘yinchi **1-fan** va **2-fan**ni o‘zi tanlaydi: Matematika, Ona tili, O‘zbekiston tarixi,
  Fizika, Kimyo, Biologiya, Geografiya, Ingliz tili.
- Bot **majburiy fanlar**ni avtomatik qo‘shadi: Matematika, Ona tili, O‘zbekiston tarixi.
- Jami **90 ta savol**:

  | Bo‘lim          | Savollar | Har to‘g‘ri javob |
  |-----------------|----------|-------------------|
  | 1-fan           | 30       | 3.1 ball          |
  | 2-fan           | 30       | 2.1 ball          |
  | Majburiy fanlar | 3 × 10   | 1.1 ball          |

  Eng yuqori ball — **189**.
- Bir o‘yinchiga tushgan savollar fandagi hamma savollar tugamaguncha qaytarilmaydi.
- Javob A–D tugmalari bilan yoki `A`–`D` / `1`–`4` yozib beriladi.

### 🔢 Son topish

Kompyuter son o‘ylaydi, o‘yinchi uni topadi. Har urinishdan keyin "kattaroq" yoki "kichikroq"
degan maslahat chiqadi.

| Daraja | Oraliq | Urinishlar |
|--------|--------|------------|
| oson   | 1–50   | 8          |
| o‘rta  | 1–100  | 10         |
| qiyin  | 1–500  | 12         |

Noto‘g‘ri kiritilgan qiymat (harf yoki oraliqdan tashqari son) urinish hisoblanmaydi.

### 🧠 Viktorina (konsol)

Oddiy viktorina: mavzu va daraja tanlanadi.

Har bir o‘yin uchun eng yaxshi 10 ta natija `rekordlar.json` faylida saqlanadi.

## O‘rnatish

Kerak bo‘ladi: **Python 3.10+**

```bash
git clone https://github.com/Sirojiddin2005/11-oyin.git
cd 11-oyin
pip install -r requirements.txt
```

## Ishga tushirish

### Konsolda

```bash
py main.py
```

Konsol versiyasiga token kerak emas.

### Telegram botda

1. [@BotFather](https://t.me/BotFather) orqali bot yarating va token oling.
2. `.env.example` faylidan nusxa olib, nomini `.env` qiling.
3. `.env` ichiga tokenni yozing:
   ```
   BOT_TOKEN=sizning_tokeningiz
   ADMIN_ID=
   ```
4. Botni ishga tushiring:
   ```bash
   py bot.py
   ```

> ⚠️ `.env` faylini hech kimga bermang va GitHub'ga yuklamang. Bu fayl `.gitignore` ro‘yxatida
> turgani uchun git uni o‘zi yuklamaydi.

### Bot buyruqlari

| Buyruq   | Vazifasi                               |
|----------|----------------------------------------|
| `/start` | Bosh menyu                             |
| `/bekor` | Joriy o‘yinni to‘xtatish               |
| `/myid`  | O‘z Telegram id'ingizni bilish         |
| `/admin` | Admin panel (faqat admin uchun)        |

### Admin panel

1. Botga `/myid` yozing va chiqqan raqamni `.env` faylidagi `ADMIN_ID=` qatoriga yozing.
2. Botni qayta ishga tushiring.
3. `/admin` orqali savol qo‘shish, savol o‘chirish va savollar sonini ko‘rish mumkin.

## Fayl tuzilmasi

```
11-oyin/
├── main.py           ← konsol menyusi
├── oyin.py           ← o‘yin qoidalari va konsol o‘yini
├── bot.py            ← Telegram bot (aiogram 3)
├── storage.py        ← JSON fayllarni o‘qish va yozish
├── savollar.json     ← savollar banki
├── rekordlar.json    ← rekordlar
├── requirements.txt  ← kerakli kutubxonalar
└── .env.example      ← token namunasi
```

## Savollar haqida

Savollar DTM dasturi mavzulariga mos keladigan original mashq savollari. Rasmiy imtihon savollari
mualliflik huquqi bilan himoyalangan, shuning uchun ular loyihaga ko‘chirilmagan.
