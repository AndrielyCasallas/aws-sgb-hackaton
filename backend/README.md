# Hackathon Backend

Backend modular para hackathons y game jams basado en FastAPI, SQLAlchemy async,
MySQL, JWT, bcrypt y RBAC.

## Desarrollo local

```bash
cp .env.example .env
uv sync
uv run uvicorn app.main:app --reload
```

El registro y las rutas de negocio requieren `X-API-Key`. Las rutas protegidas
además requieren `Authorization: Bearer <token>`. El login no requiere la API
key para ser compatible con el flujo OAuth2 de Swagger.

Endpoints principales:

- `POST /api/v1/events`: solo `admin`.
- `GET /api/v1/events`: cualquier usuario autenticado.
- `POST /api/v1/projects`: `participant` y `admin`.
- `GET /api/v1/projects`: `jury` y `admin`.

El login utiliza el estándar OAuth2 Password. En Swagger, escribe el correo
electrónico en el campo `username`; ese valor se valida y se usa como email:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "X-API-Key: TU_API_KEY" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=usuario@example.com&password=password123"
```

## Docker

```bash
cp .env.example .env
docker compose up --build
```