# PTI Analytics

Plataforma interna de análisis publicitario de **PTI Consulting Partner**.  
Gestiona clientes con cuentas de Google Ads y Meta Ads, genera reportes con branding PTI, insights con IA (Claude) e importa datos desde Excel o Google Sheets.

---

## Stack

| Capa | Tecnología |
|------|-----------|
| Frontend | Next.js 14 (App Router) + Tailwind CSS + Recharts |
| Backend | FastAPI (Python 3.11) + Celery |
| Base de datos | PostgreSQL + Redis |
| IA | Claude claude-sonnet-4-20250514 (Anthropic) |
| Deploy | Frontend → Netlify · Backend → Railway |

---

## Setup local

### 1. Clonar el repositorio

```bash
git clone <repo-url>
cd pti-analytics
```

### 2. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# → Editá .env con tus credenciales
```

Levantá PostgreSQL y Redis localmente (o usá Docker):

```bash
docker run -d --name pti-pg -e POSTGRES_DB=pti_analytics -e POSTGRES_USER=user -e POSTGRES_PASSWORD=password -p 5432:5432 postgres:15
docker run -d --name pti-redis -p 6379:6379 redis:7
```

Ejecutá las migraciones / inicialización:

```bash
# Crea todas las tablas (usa SQLAlchemy create_all en startup)
uvicorn main:app --reload

# En otra terminal: seed de datos de prueba
python scripts/seed.py
```

Levantá el worker de Celery:

```bash
celery -A celery_app worker --loglevel=info
celery -A celery_app beat --loglevel=info   # tareas programadas
```

### 3. Frontend

```bash
cd frontend
npm install

cp .env.example .env.local
# NEXT_PUBLIC_API_URL=http://localhost:8000

npm run dev
```

Abrí [http://localhost:3000](http://localhost:3000)

**Credenciales de prueba (después del seed):**

| Email | Password | Rol |
|-------|----------|-----|
| admin@pticonsultingpartner.com | Admin1234! | Admin |
| consultor@pticonsultingpartner.com | Editor1234! | Editor |

---

## Variables de entorno

### Backend (`backend/.env`)

```env
DATABASE_URL=postgresql+asyncpg://user:password@localhost/pti_analytics
REDIS_URL=redis://localhost:6379/0

JWT_SECRET=genera-un-string-aleatorio-largo
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=7

GOOGLE_CLIENT_ID=xxx.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=xxx
GOOGLE_DEVELOPER_TOKEN=xxx
GOOGLE_REDIRECT_URI=https://tu-backend.railway.app/auth/google/callback

META_APP_ID=xxx
META_APP_SECRET=xxx
META_REDIRECT_URI=https://tu-backend.railway.app/auth/meta/callback

ANTHROPIC_API_KEY=sk-ant-xxx

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=tu@gmail.com
SMTP_PASSWORD=app-password-de-gmail

FRONTEND_URL=https://pti-analytics.netlify.app
ENVIRONMENT=production
ALLOWED_ORIGINS=["https://pti-analytics.netlify.app"]

# Opcional: para Google Sheets privados (cuenta de servicio)
GOOGLE_SHEETS_CREDENTIALS_JSON={"type":"service_account",...}
```

### Frontend (`frontend/.env.local`)

```env
NEXT_PUBLIC_API_URL=https://pti-analytics.railway.app
```

---

## Deploy en Railway (backend)

1. Creá un proyecto en [railway.app](https://railway.app)
2. Agregá los plugins **PostgreSQL** y **Redis** (se generan `DATABASE_URL` y `REDIS_URL` automáticamente)
3. Conectá el repositorio de GitHub → Railway detecta el `Dockerfile` en `backend/`
4. Configurá las variables de entorno listadas arriba en el panel de Railway
5. Railway hace el build y deploy automáticamente en cada push

Para el worker de Celery, creá un segundo servicio en el mismo proyecto con el comando:
```
celery -A celery_app worker -B --loglevel=info
```

---

## Deploy en Netlify (frontend)

1. Conectá el repositorio en [netlify.com](https://netlify.com)
2. El `netlify.toml` ya configura:
   - Base: `frontend/`
   - Build: `npm run build`
   - Plugin: `@netlify/plugin-nextjs`
3. Agregá la variable de entorno `NEXT_PUBLIC_API_URL` en la configuración del sitio
4. Deploy automático en cada push a `main`

---

## Configurar OAuth

### Google Ads

1. Ir a [Google Cloud Console](https://console.cloud.google.com) → APIs & Services → Credentials
2. Crear **OAuth 2.0 Client ID** de tipo "Web application"
3. Agregar URI autorizado: `https://tu-backend.railway.app/auth/google/callback`
4. Habilitar la **Google Ads API** en el proyecto
5. Obtener un **Developer Token** en [Google Ads Manager](https://ads.google.com) → Tools → API Center
6. Copiar `Client ID`, `Client Secret` y `Developer Token` al `.env`

### Meta Ads

1. Ir a [Meta for Developers](https://developers.facebook.com)
2. Crear una app de tipo **Business**
3. Agregar el producto **Marketing API**
4. En Settings → Basic: copiar `App ID` y `App Secret`
5. En OAuth redirect URIs agregar: `https://tu-backend.railway.app/auth/meta/callback`
6. Solicitar los permisos: `ads_read`, `ads_management`, `business_management`

---

## Importar datos desde Excel / Google Sheets

### Excel / CSV

1. Ir a `/clients/{id}/settings`
2. Hacer clic en "Subir Excel / CSV"
3. Seleccionar el archivo (.xlsx, .xls o .csv)
4. El sistema muestra una preview con las columnas detectadas
5. Mapear cada columna del archivo a la métrica correspondiente
6. Confirmar la importación

**Columnas mínimas requeridas:** `Nombre de campaña`, `Fecha`, `Gasto`

### Google Sheets

1. El Sheet debe ser **público** (o configurar credenciales de cuenta de servicio en `GOOGLE_SHEETS_CREDENTIALS_JSON`)
2. Pegar la URL del Sheet en el campo "Vincular Google Sheets"
3. Mismo proceso de mapeo de columnas

---

## Primer login

1. Accedé a `https://pti-analytics.netlify.app/login`
2. Si usaste el seed: `admin@pticonsultingpartner.com` / `Admin1234!`
3. Si es producción limpia: creá el primer usuario admin con:

```bash
# En el servidor Railway, ejecutar una vez:
cd backend
python -c "
import asyncio
from database import AsyncSessionLocal, init_db
from models import User, UserRole
from routers.auth import hash_password
import uuid

async def create_admin():
    await init_db()
    async with AsyncSessionLocal() as db:
        user = User(
            id=str(uuid.uuid4()),
            email='admin@pticonsultingpartner.com',
            name='Admin PTI',
            role=UserRole.admin,
            hashed_password=hash_password('TuPasswordSeguro!'),
            is_active=True,
        )
        db.add(user)
        await db.commit()
        print('Admin creado')

asyncio.run(create_admin())
"
```

4. Crear el primer cliente: `/clients/new`
5. Conectar cuentas: `/clients/{id}/settings` → Conectar Google Ads y/o Meta Ads
6. Hacer sync manual: botón "Sync" en la topbar
7. Invitar al cliente viewer: `/clients/{id}/settings` → Gestión de accesos

---

## Estructura del repositorio

```
pti-analytics/
├── backend/
│   ├── main.py              # FastAPI app
│   ├── config.py            # Settings con pydantic-settings
│   ├── database.py          # SQLAlchemy async
│   ├── models.py            # ORM models
│   ├── schemas.py           # Pydantic schemas
│   ├── dependencies.py      # Auth dependencies
│   ├── celery_app.py        # Celery + Beat scheduler
│   ├── tasks.py             # Tareas async (sync, reports, token renewal)
│   ├── routers/
│   │   ├── auth.py          # Login, OAuth, invites
│   │   ├── clients.py       # CRUD clientes + import Excel/Sheets
│   │   ├── dashboard.py     # KPIs, timeseries, alertas
│   │   ├── campaigns.py     # Listado y export CSV
│   │   ├── reports.py       # CRUD reportes, PDF, compartir
│   │   ├── ai.py            # Análisis con Claude
│   │   └── admin.py         # Usuarios y health
│   └── services/
│       ├── google_ads.py    # Sync Google Ads API
│       ├── meta_ads.py      # Sync Meta Marketing API
│       ├── claude_ai.py     # Integración Claude API
│       ├── import_service.py# Importar Excel / Google Sheets
│       ├── report_generator.py # PDF (WeasyPrint) + CSV
│       └── email_service.py # SMTP para invites y alertas
├── frontend/
│   ├── app/
│   │   ├── (auth)/login/    # Página de login
│   │   ├── (app)/           # Layout con sidebar
│   │   │   ├── clients/     # Lista de clientes
│   │   │   └── clients/[id]/
│   │   │       ├── dashboard/    # Dashboard con KPIs
│   │   │       ├── campaigns/    # Tabla de campañas
│   │   │       ├── reports/      # Constructor de reportes
│   │   │       ├── ai-insights/  # Análisis IA
│   │   │       └── settings/     # OAuth + import
│   │   └── share/[token]/   # Reporte público
│   ├── components/
│   │   ├── layout/          # Sidebar, Topbar, PageHeader
│   │   ├── dashboard/       # KPICard, TimeseriesChart, etc.
│   │   ├── ai/              # InsightCard, RecommendationList
│   │   ├── reports/         # ReportCard
│   │   ├── ui/              # PlatformChip, StatusPill, DateRangePicker
│   │   └── shared/          # LoadingSpinner, EmptyState, ErrorBoundary
│   ├── lib/
│   │   ├── api.ts           # Todas las llamadas al backend
│   │   ├── auth.ts          # JWT helpers
│   │   └── utils.ts         # Formateo, colores, fechas
│   └── types/index.ts       # Tipos TypeScript
└── README.md
```

---

## Soporte

PTI Consulting Partner — [pticonsultingpartner.com](https://pticonsultingpartner.com)  
contacto@pticonsultingpartner.com
