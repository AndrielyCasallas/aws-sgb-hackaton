# ForgeHub Hackathon Platform

Plataforma open-source para gestionar hackathons y game jams. Incluye:

- API modular con FastAPI, SQLAlchemy async y MySQL.
- Autenticación JWT con bcrypt y control de acceso por roles.
- Frontend responsive con React, Vite y TypeScript.
- Creación de eventos y proyectos.
- Evaluación de proyectos por jurados y administradores.
- Resultados visibles para cada participante.
- Docker Compose con Nginx como único punto de entrada.
- Conexión a un servidor MySQL externo.

## Estructura

```text
hackaton/
├── backend/                  # API FastAPI
├── frontend/                 # SPA React + Vite
├── docker-compose.yml        # Stack completo
├── FRONTEND_API_CONTRACT.md  # Contrato HTTP para el frontend
└── README.md
```

## Requisitos

- Docker y Docker Compose, o:
  - Python 3.11+
  - uv
  - Node.js 22+
  - npm

## Configuración local

```bash
cp .env.example .env
```

Edita únicamente el `.env` de la raíz. Configura la IP o hostname del servidor
MySQL externo en `MYSQL_HOST`, las URLs públicas, contraseñas, `JWT_SECRET_KEY`
y `API_KEY`. `VITE_API_KEY` debe tener el mismo valor que `API_KEY`.
Los archivos `.env` están ignorados por Git y nunca deben subirse.

### Ejecutar con Docker

```bash
docker compose up -d --build
```

URLs (usando el puerto configurado en `GATEWAY_PORT`):

- Aplicación: http://localhost:18437
- API: http://localhost:18437/api/v1
- Swagger: http://localhost:18437/docs

Nginx funciona como puente inverso: `/` se dirige al frontend y `/api/` a la
API. Los servicios `api` y `frontend` no publican puertos en el host; solo están
expuestos dentro de la red Docker `hackaton_net`. Cambia `GATEWAY_PORT` al
puerto que deba consumir tu gateway.

Para detener el stack:

```bash
docker compose down
```

El Compose no crea ni administra MySQL. La base de datos debe existir fuera de
Docker y ser accesible desde el contenedor de la API.

Para detenerlo:

```bash
docker compose down
```

### Ejecutar por separado

Backend:

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Roles

| Acción | participant | jury | admin |
|---|---:|---:|---:|
| Leer eventos | Sí | Sí | Sí |
| Crear eventos | No | No | Sí |
| Crear proyectos | Sí | No | Sí |
| Leer todos los proyectos | No | Sí | Sí |
| Calificar proyectos | No | Sí | Sí |
| Ver resultados propios | Sí | No aplica | Sí |

El backend siempre valida estas restricciones; el frontend solo oculta o
muestra acciones para mejorar la experiencia.

## Validación

Backend:

```bash
cd backend
uv run ruff check app tests
uv run python -m pytest -q
```

Frontend:

```bash
cd frontend
npm run lint
npm run build
```

## Documentación

Consulta [FRONTEND_API_CONTRACT.md](./FRONTEND_API_CONTRACT.md) para requests,
respuestas JSON, headers, roles, errores y variables de entorno.

## Seguridad

- No subas `.env`, contraseñas, tokens ni claves privadas.
- Genera un `JWT_SECRET_KEY` nuevo para cada ambiente.
- Cambia `MYSQL_PASSWORD` y `API_KEY`.
- La API key usada por el frontend es visible en el navegador; no debe tratarse
  como un secreto fuerte. La autorización real depende del JWT y RBAC.
