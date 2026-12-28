# مساعد شخصي محلي للبرمجة والاستخدام اليومي (Ollama + التطوير الذاتي)

مشروع ذكاء اصطناعي شخصي يعمل **بالكامل محلياً عبر Ollama** بدون أي اعتماد على OpenAI أو Claude أو أي API سحابي خارجي.

يجمع المشروع بين:
- **اتصال مباشر بـ Ollama عبر `httpx` فقط** (النموذج الافتراضي: `qwen2.5-coder:7b`).
- **قاعدة معرفة (RAG) خفيفة** مبنية على `SQLite + FTS5` لدعم ملفات الكود والنصوص وملفات PDF.
- **آلية تطوير ذاتي** تستخلص قواعد سلوكية من تقييمات 👎 أو أمر `/feedback` وتحفظها في `data/system_rules.json` مع رقم إصدار وسجل تطور.
- **واجهتان**: بوت تيليجرام (`bot.py`) بأزرار تقييم 👍 / 👎، وواجهة طرفية (`cli.py`).

---

## هيكل المشروع

```text
Ai/
├── config.py                # تحميل الإعدادات ومتغيرات البيئة
├── ollama_client.py         # عميل Ollama المباشر عبر httpx
├── knowledge.py             # قاعدة المعرفة (SQLite + FTS5)
├── evolution.py             # التطوير الذاتي وحفظ القواعد في data/system_rules.json
├── assistant.py             # منطق المحادثة الموحّد (System Prompt + القواعد + RAG)
├── bot.py                   # بوت تيليجرام مع أزرار 👍 / 👎 والأوامر
├── cli.py                   # واجهة طرفية للتجربة المحلية
├── data/
│   ├── .gitkeep
│   ├── system_rules.json    # تُنشأ تلقائياً (القواعد + الإصدار + سجل التطور)
│   └── knowledge.db         # تُنشأ تلقائياً وتُستبعد من Git
├── tests/
│   ├── test_evolution.py    # اختبارات evolution.py
│   └── test_knowledge.py    # اختبارات knowledge.py
├── requirements.txt
├── .env.example
├── .gitignore
└── render.yaml
```

---

## التشغيل المحلي السريع

1. **تثبيت التبعيات:**
   ```bash
   pip install -r requirements.txt
   ```

2. **إعداد ملف البيئة:**
   ```bash
   cp .env.example .env
   ```
   عدّل القيم داخل `.env` (`OLLAMA_URL`, `OLLAMA_MODEL`, `TELEGRAM_TOKEN`).

3. **تشغيل الواجهة الطرفية:**
   ```bash
   python cli.py
   ```

4. **تشغيل بوت تيليجرام:**
   ```bash
   python bot.py
   ```

5. **تشغيل الاختبارات:**
   ```bash
   pytest -v
   ```

---

## أوامر البوت والواجهة الطرفية

- `/status` — فحص اتصال Ollama وحالة قاعدة المعرفة وإصدار القواعد.
- `/rules` — عرض قواعد التطوير الذاتي الحالية.
- `/delrule <id>` — حذف قاعدة حسب رقمها.
- `/feedback <ملاحظة>` — إضافة قاعدة سلوكية جديدة من ملاحظتك.
- `/ingest <مسار>` — فهرسة ملف (كود/نص/PDF) أو مجلد كامل داخل قاعدة المعرفة.
- `/clear` — مسح سياق المحادثة الحالي (في تيليجرام).

---

## إعداد Google Colab كخادم Ollama (من الهاتف)

افتح دفتراً جديداً على [Google Colab](https://colab.research.google.com/)، وغيّر نوع بيئة التشغيل إلى **T4 GPU**، ثم شغّل الخلايا التالية بالترتيب:

### 1. تثبيت Ollama وتشغيله
```bash
!curl -fsSL https://ollama.com/install.sh | sh
!nohup ollama serve > /tmp/ollama.log 2>&1 &
!sleep 5
!ollama pull qwen2.5-coder:7b
```

### 2. فتح نفق عام عبر Cloudflare Tunnel (بدون حساب)
```bash
!wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O /usr/local/bin/cloudflared
!chmod +x /usr/local/bin/cloudflared
!nohup cloudflared tunnel --url http://127.0.0.1:11434 > /tmp/tunnel.log 2>&1 &
!sleep 5
!grep -o "https://[-a-z0-9.]*\.trycloudflare\.com" /tmp/tunnel.log | head -n 1
```
انسخ الرابط الذي سيظهر (مثل `https://xxxx-xx-xx.trycloudflare.com`) — هذا هو قيمة متغير `OLLAMA_URL`.

> **ملاحظة:** رابط `trycloudflare.com` يتغير كلما أعدت تشغيل جلسة Colab. عند إعادة التشغيل، حدّث قيمة `OLLAMA_URL` في لوحة Render فقط.

---

## النشر على Render خطوة بخطوة (من الهاتف)

1. **إنشاء بوت تيليجرام:**
   - افتح `@BotFather` في تيليجرام وأرسل `/newbot`.
   - اتبع الخطوات وانسخ التوكن (`TELEGRAM_TOKEN`).

2. **ربط المستودع مع Render:**
   - افتح [dashboard.render.com](https://dashboard.render.com/) وسجّل الدخول بحساب GitHub.
   - اضغط **New +** ← **Web Service**.
   - اختر هذا المستودع من GitHub.

3. **ضبط إعدادات الخدمة:**
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python bot.py`
   - (يوجد أيضاً ملف `render.yaml` جاهز إذا أردت استخدام **Blueprint**).

4. **إضافة متغيرات البيئة (Environment Variables):**
   - `TELEGRAM_TOKEN` = التوكن من `@BotFather`
   - `OLLAMA_URL` = الرابط العام من خطوة Google Colab (مثل `https://xxxx.trycloudflare.com`)
   - `OLLAMA_MODEL` = `qwen2.5-coder:7b` (أو أي نموذج آخر حمّلته على Ollama)
   - `ALLOWED_USER_IDS` = *(اختياري)* رقم حسابك في تيليجرام لحصر البوت لك وحدك

5. **النشر:**
   - اضغط **Create Web Service** وانتظر اكتمال البناء.
   - البوت يبدأ تلقائياً خادم فحص صحة بسيط على `PORT` ليستجيب لـ Render بنجاح، ويعمل بالوقت نفسه بوضع `polling`.
   - افتح البوت في تيليجرام وأرسل `/status` للتأكد من اتصال Ollama.

---

## القيود التي يلتزم بها المشروع
- لا يحتوي `requirements.txt` أو الكود على مكتبة `openai` أو `anthropic`.
- لا يتم إرسال أي بيانات إلى API ذكاء اصطناعي سحابي خارجي.
- ملف `.gitignore` يستبعد `.env` وملفات قاعدة البيانات `*.db` و`__pycache__/`.
