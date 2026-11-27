from sqlalchemy import create_engine, text
from src.config import DATABASE_URL, ROOT

def main():
    engine = create_engine(DATABASE_URL)
    ddl = (ROOT / "sql" / "001_create_schemas.sql").read_text(encoding="utf-8")
    with engine.begin() as conn:
        # Execute statements individually to keep compatibility with PostgreSQL drivers.
        for statement in ddl.split(";"):
            if statement.strip():
                conn.execute(text(statement))
    print("Database schemas and tables are ready.")

if __name__ == "__main__":
    main()
