import os
from sqlalchemy import create_engine, text

u = os.environ.get("DATABASE_URL")
print("DATABASE_URL (repr):", repr(u))
print("Tem DATABASE_URL?", bool(u))

if not u:
    raise SystemExit("Defina a variável DATABASE_URL e rode novamente.")

engine = create_engine(u, future=True)
with engine.connect() as conn:
    print("Conectando com SQLAlchemy engine...")
    version = conn.execute(text("select version()")).scalar_one()
    print("OK! Versão do servidor:", version)
