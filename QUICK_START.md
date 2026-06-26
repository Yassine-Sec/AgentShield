# 🚀 AgentShield v0.2 - دليل البدء السريع (Quick Start Guide)

## 📋 المتطلبات

- **Python**: 3.10+ 
- **PostgreSQL**: 14+
- **Redis**: 6.0+
- **Node.js**: 18+ (للـ Frontend)

---

## ⚡ البدء السريع (5 دقائق)

### 1️⃣ استنساخ المشروع وتثبيت المتطلبات

```bash
# نسخ المستودع
git clone https://github.com/yourusername/agentshield-v0.2.git
cd agentshield-v0.2

# إنشاء بيئة Python افتراضية
python -m venv venv
source venv/bin/activate  # على Windows: venv\Scripts\activate

# تثبيت المتطلبات
pip install -r requirements.txt
```

### 2️⃣ إعداد المتغيرات البيئية

```bash
# نسخ قالب المتغيرات
cp .env.example .env

# تحرير الملف وإضافة القيم الفعلية
nano .env  # أو استخدم محررك المفضل
```

**القيم الأساسية المطلوبة**:
```bash
APP_ENV=development
JWT_SECRET_KEY=your-secure-key-here
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
REDIS_URL=redis://localhost:6379/0
DATABASE_URL=postgresql://user:password@localhost:5432/agentshield
```

### 3️⃣ تشغيل البيانات الأساسية

```bash
# إنشاء قاعدة البيانات والجداول
alembic upgrade head

# تشغيل Redis (في نافذة منفصلة)
redis-server

# تشغيل Celery worker (اختياري للمهام الخلفية)
celery -A app.celery_worker worker --loglevel=info
```

### 4️⃣ بدء الخادم

```bash
# تشغيل FastAPI
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# سيكون الخادم متاحاً على: http://localhost:8000
```

### 5️⃣ اختبار الخادم

```bash
# اختبار التحقق الأساسي
curl http://localhost:8000/api/health

# الرد المتوقع:
# {"status": "healthy", "environment": "development", "version": "0.2"}
```

---

## 🔐 الميزات الأمنية المُطبقة

### ✅ P0 - الأولوية القصوى

| الميزة | الملف | الحالة |
|--------|------|--------|
| **Input Validation & Sanitization** | `app/core/input_validator.py` | ✅ تم |
| **JWT & RBAC** | `app/core/jwt_auth.py` | ✅ تم |
| **Rate Limiting** | `app/dependencies.py` | ✅ تم |
| **KMS Encryption** | `app/core/kms.py` | ✅ تم |
| **Tenant Isolation** | `app/routes/scan.py` | ✅ تم |
| **Audit Logging** | `app/routes/defense.py` | ✅ تم |
| **Security Headers** | `app/main.py` | ✅ تم |
| **CORS Protection** | `app/main.py` | ✅ تم |

### 🔜 P1 - المتوسطة (قريباً)

- Stripe Payment Integration
- Team Members Management
- Advanced Audit Trail

### 🔮 P2 - المتقدمة (قريباً)

- SDK Circuit Breaker Enhancements
- Sentry Integration
- Performance Monitoring

---

## 📝 اختبار الميزات الأمنية

### 1️⃣ اختبار Input Validation

```bash
# ✅ طلب صحيح
curl -X POST http://localhost:8000/api/v1/scan/start \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "target_code": "def vulnerable_func():\n    pass",
    "max_parallel_rooms": 3,
    "timeout_seconds": 15
  }'

# ❌ سيفشل - حد أقصى للحجم
curl -X POST http://localhost:8000/api/v1/scan/start \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d "{\"target_code\": \"$(python -c 'print(\"a\" * 200000)')\"}"
```

### 2️⃣ اختبار RBAC

```bash
# إنشاء tokens بأدوار مختلفة
# viewer token - لن يكون قادراً على بدء الفحوصات
# analyst token - يمكنه بدء الفحوصات
# admin token - يمكنه إدارة المستأجرين
```

### 3️⃣ اختبار Rate Limiting

```bash
# محاولة تجاوز حد المعدل
for i in {1..10}; do
  curl -X POST http://localhost:8000/api/v1/scan/start \
    -H "Authorization: Bearer YOUR_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"target_code": "test", "max_parallel_rooms": 3, "timeout_seconds": 15}'
done

# الطلبات 6+ ستحصل على 429 Too Many Requests
```

### 4️⃣ اختبار Tenant Isolation

```bash
# المستخدم من tenant-a لا يمكنه رؤية فحوصات tenant-b
curl -X GET http://localhost:8000/api/v1/scan/scan-from-tenant-b/status \
  -H "Authorization: Bearer TENANT_A_TOKEN"

# الرد: 403 Forbidden
```

---

## 🧪 تشغيل الاختبارات الأمنية

```bash
# تثبيت pytest
pip install pytest pytest-asyncio

# تشغيل جميع الاختبارات
pytest tests/test_security.py -v

# تشغيل اختبار معين
pytest tests/test_security.py::TestInputValidation::test_sanitize_text_removes_html -v

# تشغيل مع تقرير التغطية
pytest tests/test_security.py --cov=app --cov-report=html
```

---

## 📊 البنية الهندسية

```
agentshield-v0.2/
├── app/
│   ├── core/
│   │   ├── input_validator.py      # ✅ تحقق من المدخلات
│   │   ├── jwt_auth.py             # ✅ JWT & RBAC
│   │   ├── kms.py                  # ✅ تشفير المفاتيح
│   │   ├── ai_router.py            # AI models routing
│   │   └── ...
│   ├── routes/
│   │   ├── auth_router.py          # ✅ المصادقة المحسّنة
│   │   ├── scan.py                 # ✅ الفحوصات الآمنة
│   │   ├── admin_router.py         # ✅ الإدارة
│   │   ├── defense.py              # ✅ تدقيق التحقق
│   │   └── ...
│   ├── main.py                     # ✅ FastAPI app
│   ├── config.py                   # ✅ إعدادات آمنة
│   ├── dependencies.py             # ✅ Rate Limiting
│   └── __init__.py
├── sdk/
│   └── client.py                   # ✅ Circuit Breaker محسّن
├── tests/
│   └── test_security.py            # ✅ اختبارات أمنية
├── SECURITY_GUIDE.md               # ✅ دليل أمني شامل
├── .env.example                    # ✅ قالب المتغيرات
├── requirements.txt
└── README.md
```

---

## 🔍 التحقق من الإعدادات

```bash
# التحقق من أن الإعدادات صحيحة
python -c "
from app.config import settings
print('✅ APP_ENV:', settings.APP_ENV)
print('✅ JWT_SECRET_KEY: ***' + settings.JWT_SECRET_KEY[-5:])
print('✅ REDIS_URL:', settings.REDIS_URL)
print('✅ DATABASE_URL: ***')
print('✅ Configuration validated successfully!')
"
```

---

## 🐛 استكشاف الأخطاء

### المشكلة: "ModuleNotFoundError: No module named 'app'"

```bash
# التأكد من أنك في الدليل الصحيح
cd agentshield-v0.2

# إعادة تثبيت المتطلبات
pip install -r requirements.txt
```

### المشكلة: "ConnectionRefusedError: Can't connect to Redis"

```bash
# تأكد من تشغيل Redis
redis-server

# أو تحقق من REDIS_URL في .env
# redis-cli ping  # يجب أن يرد PONG
```

### المشكلة: "JWT_SECRET_KEY is not properly configured"

```bash
# تأكد من أنك عينت JWT_SECRET_KEY في .env
echo "JWT_SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')" >> .env
```

---

## 📚 الموارد الإضافية

- **[SECURITY_GUIDE.md](SECURITY_GUIDE.md)** - دليل أمني شامل
- **[FastAPI Documentation](https://fastapi.tiangolo.com/)** - توثيق FastAPI
- **[OWASP Top 10](https://owasp.org/www-project-top-ten/)** - معايير الأمان
- **[JWT Best Practices](https://tools.ietf.org/html/rfc8949)** - أفضل الممارسات

---

## 🎯 الخطوات التالية

- [ ] **اختبار محلي شامل** على جهازك
- [ ] **تشغيل الاختبارات الأمنية**: `pytest tests/test_security.py`
- [ ] **توثيق الـ API**: http://localhost:8000/api/docs
- [ ] **نشر على الـ Staging**: تجهيز البيئة الاختبارية
- [ ] **Penetration Testing**: مع متخصص أمان خارجي

---

## 💬 الدعم

- 📧 البريد الإلكتروني: security@agentshield.io
- 🐛 الأخطاء: https://github.com/yourusername/agentshield-v0.2/issues
- 📖 التوثيق: https://docs.agentshield.io

---

**آخر تحديث**: 2026-06-24  
**الإصدار**: 0.2  
**الحالة**: 🟢 جاهز للـ Development
