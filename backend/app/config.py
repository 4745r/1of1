"""Configuração lida de variáveis de ambiente (nada de credencial no código)."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # API: segredo do JWT e origem permitida no CORS
    jwt_secret: str | None = None
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    frontend_origin: str = "http://localhost:5173"

    # Usados só pelo seed (carga inicial)
    admin_nome: str = "Administrador"
    admin_email: str | None = None
    admin_password: str | None = None

    @property
    def database_url(self) -> URL:
        # URL.create escapa caracteres especiais da senha corretamente.
        return URL.create(
            "postgresql+psycopg2",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


settings = Settings()
