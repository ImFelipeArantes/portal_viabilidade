import os
from pathlib import Path
from dotenv import load_dotenv

# Carrega o .env ANTES de verificar o engine
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Importa pymysql apenas quando o banco configurado for MySQL
db_engine = os.getenv("DB_ENGINE", "mysql").lower()
if db_engine != "sqlite":
    import pymysql
    pymysql.install_as_MySQLdb()
