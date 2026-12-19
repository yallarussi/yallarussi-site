-- يلا روسي — جداول الاشتراك في الإيميل وإشعارات الموقع
-- D1 (Cloudflare). التنفيذ: wrangler d1 execute yr --file=schema.sql

CREATE TABLE IF NOT EXISTS subscribers (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  email        TEXT NOT NULL UNIQUE,        -- مخزّن lowercase، من غير مسافات
  token        TEXT NOT NULL,               -- توكن التفعيل وإلغاء الاشتراك (عشوائي، ٣٢ بايت)
  status       TEXT NOT NULL DEFAULT 'pending', -- pending | confirmed | unsubscribed
  source       TEXT,                        -- المسار اللي اتجمع منه الإيميل
  created_at   TEXT NOT NULL,
  confirmed_at TEXT,
  unsub_at     TEXT,
  last_sent_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_subscribers_status ON subscribers(status);

CREATE TABLE IF NOT EXISTS push_subs (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  endpoint     TEXT NOT NULL UNIQUE,
  p256dh       TEXT NOT NULL,
  auth         TEXT NOT NULL,
  tz_offset    INTEGER NOT NULL DEFAULT 120,  -- دقايق الفرق عن UTC (القاهرة = 120)
  status       TEXT NOT NULL DEFAULT 'active',
  created_at   TEXT NOT NULL,
  last_sent_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_push_status ON push_subs(status);

-- سجل الإرسال: يمنع أكتر من إشعار في اليوم لنفس الجهاز، وبيسجّل الرسايل الأسبوعية
CREATE TABLE IF NOT EXISTS sends (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  kind       TEXT NOT NULL,   -- push | weekly
  target     TEXT NOT NULL,   -- endpoint أو إيميل
  sent_at    TEXT NOT NULL,
  ok         INTEGER NOT NULL DEFAULT 1,
  error      TEXT
);
CREATE INDEX IF NOT EXISTS idx_sends_target ON sends(target, sent_at);
