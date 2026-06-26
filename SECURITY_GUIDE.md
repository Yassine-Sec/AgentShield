# 🛡️ AgentShield v0.2 - شامل الأمان والتحكم (Security & Compliance Guide)

## 📋 جدول المحتويات
1. [نظرة عامة على الخطة الأمنية](#نظرة-عامة)
2. [الأولويات (P0, P1, P2)](#الأولويات)
3. [تطبيق التحسينات](#تطبيق-التحسينات)
4. [الاختبارات والتحقق](#الاختبارات-والتحقق)
5. [نصائح المقابلة التقنية](#نصائح-المقابلة-التقنية)

---

## 🎯 نظرة عامة

تطبق خطة AgentShield v0.2 الأمنية معايير **OWASP** الشاملة عبر:

- **التحقق الثنائي** (Frontend + Backend)
- **الدفاع المتعمق** (Defense in Depth)
- **عزل المستأجرين** (Tenant Isolation)
- **التشفير الشامل** (Encryption at Rest & in Transit)
- **المراقبة المستمرة** (Continuous Monitoring)

---

## 🚨 الأولويات (P0, P1, P2)

### P0: الإجباري والمستعجل

#### 1️⃣ تعقيم المدخلات والتحقق منها (Sanitize & Validate)

**ملف**: `app/core/input_validator.py`

```python
from app.core.input_validator import InputValidator, SanitizationError

# تعقيم النصوص
sanitized = InputValidator.sanitize_text(user_input, allow_html=False)

# التحقق من البريد الإلكتروني
email = InputValidator.validate_email(request.email)

# التحقق من URLs
url = InputValidator.validate_url(request.url)

# التحقق من UUIDs
uuid = InputValidator.validate_uuid(scan_id)
```

**التطبيق على جميع المدخلات**:
- ✅ Forms (Login, Scan Requests)
- ✅ URLs (الملفات والروابط)
- ✅ Emails (البريد الإلكتروني)
- ✅ JSON Payloads (Pydantic models)

**الفوائد**:
- منع **XSS** (Cross-Site Scripting)
- منع **SQL Injection**
- منع **Command Injection**
- حماية من **DoS** attacks (التحقق من الحد الأقصى للحجم)

---

#### 2️⃣ إدارة بيئة الأمان (Environment & KMS)

**ملف**: `app/config.py`

**المتطلبات**:
```bash
# في ملف .env (لا تضعه في Git)
OPENAI_API_KEY=sk-proj-...
ANTHROPIC_API_KEY=sk-ant-...
JWT_SECRET_KEY=your-secure-key-here
AGENTSHIELD_KMS_MASTER_KEY=your-kms-key
SENTRY_DSN=https://...@sentry.io/...
```

**المميزات**:
- ❌ **لا hardcoding** للمفاتيح الحساسة
- ✅ التحقق الصارم في production
- ✅ تشفير المفاتيح الحساسة (Fernet)
- ✅ تعيين تلقائي للأدوار (RBAC)

**مثال الاستخدام**:
```python
from app.config import settings
from app.core.kms import encrypt_secret, decrypt_secret

# تشفير مفتاح العميل
encrypted_key = encrypt_secret(customer_api_key)

# فك التشفير عند الاستخدام
decrypted_key = decrypt_secret(encrypted_key)
```

---

#### 3️⃣ Secure Login & RBAC

**ملف**: `app/core/jwt_auth.py`

**الأدوار المتاحة**:
```python
class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"        # تحكم كامل في النظام
    ADMIN = "admin"                    # تحكم على مستوى المستأجر
    ANALYST = "analyst"                # تشغيل الفحوصات
    VIEWER = "viewer"                  # قراءة فقط
    SERVICE_ACCOUNT = "service_account" # SDK والعمليات الآلية
```

**المميزات**:
- ✅ توليد **JWT** آمن مع **expiration**
- ✅ **Refresh tokens** لإعادة التحديث
- ✅ **Tenant Isolation** (كل مستخدم محدود بمستأجره)
- ✅ **Role-Based Access Control** (RBAC)

**مثال**:
```python
from app.core.jwt_auth import require_analyst, get_current_user

@router.post("/scan/start")
async def start_scan(user: dict = Depends(require_analyst)):
    # فقط المحللون والمشرفون يمكنهم بدء الفحوصات
    tenant_id = user.get("tenant_id")
    # ...
```

---

### P1: إدارة الحسابات والدفع

#### 1️⃣ Billing & Stripe Integration

**المخطط**:
1. Frontend يرسل بيانات الدفع
2. Backend يتحقق من الطلب
3. Stripe webhook يوقع رقمياً
4. قاعدة البيانات تُحدّث حالة الاشتراك

**الأمان**:
- ✅ التحقق من **Signed Webhooks**
- ✅ عدم تخزين بيانات بطاقة الائتمان محلياً
- ✅ استخدام **Stripe API Keys** من المتغيرات فقط

---

#### 2️⃣ Team Members Management

**الميزات المخطط تنفيذها**:
- إضافة أعضاء الفريق بأدوار مختلفة
- صلاحيات محدودة (مثلاً: محلل لا يمكنه إدارة الفريق)
- سجل تدقيق لجميع التغييرات

---

### P2: المراقبة والـ SDK

#### 1️⃣ SDK Circuit Breaker (تحسينات عميقة)

**ملف**: `sdk/client.py`

**الميزات**:
```python
from sdk.client import AgentShieldClient, CircuitBreakerError

client = AgentShieldClient(
    base_url="https://api.agentshield.io",
    tenant_id="tenant-123",
    api_key="sk-...",
    verify_ssl=True,  # دائماً صحيح في production
    max_retries=3
)

try:
    result = client.log_audit("SCAN_COMPLETED", "scan_id=123")
except CircuitBreakerError:
    # الخدمة معطلة - حاول لاحقاً
    logger.error("AgentShield API is unavailable")
```

**الحالات**:
- **CLOSED**: العمل الطبيعي
- **OPEN**: حجب الطلبات لمدة 30 ثانية
- **HALF_OPEN**: اختبار التعافي (1-2 طلب)

**الفوائد**:
- حماية التطبيق الخاص بك من التعطل
- Exponential backoff (1s → 2s → 4s)
- خروج سريع من الأخطاء

---

#### 2️⃣ Runtime Monitoring مع Sentry

**الإعداد**:
```bash
export SENTRY_DSN="https://YOUR_KEY@sentry.io/YOUR_ORG"
```

**التطبيق**:
```python
@app.on_event("startup")
async def startup():
    if settings.SENTRY_DSN:
        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.APP_ENV,
            traces_sample_rate=0.05,  # 5% من الطلبات
        )
```

**الفوائد**:
- ✅ تتبع الأخطاء في production
- ✅ تنبيهات في الوقت الفعلي
- ✅ تحليل الأداء (Performance Monitoring)
- ✅ سياق البيئة والمستخدم

---

## 📝 تطبيق التحسينات

### الخطوة 1: تثبيت المكتبات
```bash
pip install -r requirements.txt
```

### الخطوة 2: إعداد متغيرات البيئة
```bash
cp .env.example .env
# حرّر .env وأضف القيم الحقيقية
```

### الخطوة 3: التحقق من الإعدادات
```bash
python -c "from app.config import settings; print('✅ Config validated')"
```

### الخطوة 4: تشغيل الخادم
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## ✅ الاختبارات والتحقق

### 1️⃣ اختبار Input Validation
```python
# ✅ صحيح
response = await client.post("/api/v1/scan/start", json={
    "target_code": "def vulnerable_func():\n    pass",
    "max_parallel_rooms": 3,
    "timeout_seconds": 15,
})

# ❌ سيفشل - محتوى خطير
response = await client.post("/api/v1/scan/start", json={
    "target_code": "<script>alert('xss')</script>",
})

# ❌ سيفشل - حد أقصى للحجم
response = await client.post("/api/v1/scan/start", json={
    "target_code": "a" * 200_000,  # أكثر من 100KB
})
```

### 2️⃣ اختبار RBAC
```python
# استخدم viewer token
@router.get("/admin/tenants")
async def list_tenants(admin: dict = Depends(require_admin)):
    # ❌ سيرفع 403 Forbidden للـ viewers
```

### 3️⃣ اختبار Tenant Isolation
```python
# المستخدم A لا يمكنه رؤية فحوصات المستخدم B
scan_b = await get_scan(scan_id_from_tenant_b)
# ❌ سيرفع 403 Forbidden

# لكن super_admin يرى الكل
@router.get("/scans/{scan_id}")
async def get_scan(user: dict = Depends(get_current_user)):
    if user.get("role") != UserRole.SUPER_ADMIN:
        verify_tenant_scope(user, run_tenant_id)
```

### 4️⃣ اختبار Rate Limiting
```bash
# 5 طلبات في الدقيقة فقط لـ /api/v1/scan/start
for i in {1..10}; do
    curl -X POST http://localhost:8000/api/v1/scan/start \
        -H "Authorization: Bearer $TOKEN" \
        -d '...'
done
# الطلبات 6-10 سترفع 429 Too Many Requests
```

---

## 🎤 نصائح المقابلة التقنية

### النقاط الرئيسية التي يجب التركيز عليها:

#### 1️⃣ الدفاع المتعمق (Defense in Depth)
```
"لم أكتفِ بالتحقق في الواجهة الأمامية فقط.
كل طلب API يُتحقق منه مجدداً في الخلفية.
المهاجم قد يتجاوز الواجهة باستخدام Postman أو cURL."
```

#### 2️⃣ عزل المستأجرين (Tenant Isolation)
```
"كل مستخدم محبوس في مستأجره.
حتى لو اخترق أحدهم البيانات، لا يمكنه رؤية بيانات آخرين.
هذا معيار أساسي في SaaS."
```

#### 3️⃣ Shift-Left Security
```
"الأمان ليس خيار إضافي.
أنه مدمج في البداية:
- Input validation (الحد من المدخلات)
- Error handling (معالجة الأخطاء بأمان)
- Rate limiting (حماية من DoS)
- Audit logging (تتبع كل شيء)"
```

#### 4️⃣ المراقبة المستمرة (Continuous Monitoring)
```
"ننشر الكود ولا نتركه.
Sentry يراقب الأخطاء في الوقت الفعلي.
مقاييس الأداء تخبرنا عن المشاكل قبل المستخدمين."
```

---

## 📊 مصفوفة الميزات الأمنية (Features Matrix)

| الميزة | الحالة | الملف | الأولوية |
|--------|--------|------|---------|
| Input Validation | ✅ تم | `input_validator.py` | P0 |
| JWT & RBAC | ✅ تم | `jwt_auth.py` | P0 |
| Rate Limiting | ✅ تم | `dependencies.py` | P0 |
| KMS Encryption | ✅ تم | `kms.py` | P0 |
| CORS Protection | ✅ تم | `main.py` | P0 |
| Security Headers | ✅ تم | `main.py` | P0 |
| Tenant Isolation | ✅ تم | `scan.py` | P0 |
| Audit Logging | ✅ تم | `defense.py` | P0 |
| Circuit Breaker (SDK) | ✅ تم | `sdk/client.py` | P2 |
| Sentry Integration | ✅ تم | `main.py` | P2 |
| Stripe Webhooks | 🔜 قريباً | TBD | P1 |
| Team Management | 🔜 قريباً | TBD | P1 |

---

## 🚀 الخطوات التالية (Next Steps)

### قريباً (يومان)
- [ ] تطبيق **Stripe Integration** مع **Signed Webhooks**
- [ ] إضافة **Team Members Management**
- [ ] تطبيق **Token Refresh** endpoints

### خلال أسبوع
- [ ] إضافة اختبارات أمنية شاملة (pytest + security-focused)
- [ ] تطبيق **API Key Management** للـ SDK
- [ ] إضافة سجلات تدقيق مع **Immutable Hash Chains**

### خلال شهر
- [ ] **Penetration Testing** متعمق (من متخصصين خارجيين)
- [ ] **OWASP Top 10** assessment
- [ ] **ISO 27001** compliance checklist

---

## 📞 الدعم والأسئلة الشائعة (FAQ)

### س: هل يمكن تعطيل التحقق من الـ SSL في Production؟
**ج**: لا بتاتاً! هذا خطير جداً. تحقق دائماً من الشهادات.

### س: كيف أسترجع كلمة المرور المفقودة؟
**ج**: JWT tokens لا تُسترجع. المستخدم يعاد تسجيله عبر OAuth.

### س: ماذا لو نسيت مفتاح KMS؟
**ج**: البيانات المشفرة تصبح غير قابلة للاسترجاع. احتفظ بالمفاتيح في مكان آمن.

### س: هل Rate Limiting يعمل مع الـ CDN؟
**ج**: نعم، استخدم `X-Forwarded-For` header للحصول على IP الحقيقي.

---

## 📚 المراجع والموارد

- [OWASP Top 10 2023](https://owasp.org/www-project-top-ten/)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)
- [Pydantic Validation](https://docs.pydantic.dev/)
- [Sentry Documentation](https://docs.sentry.io/)
- [JWT Best Practices](https://tools.ietf.org/html/rfc8949)

---

**آخر تحديث**: 2026-06-24  
**الإصدار**: 0.2  
**الحالة**: 🟢 جاهز للـ Production
