"""
Configurações centrais da aplicação.

Este módulo carrega as variáveis de ambiente e as disponibiliza
de forma tipada para o restante da aplicação, evitando hardcode
de valores sensíveis como senhas e chaves secretas.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    Classe de configurações da aplicação.
    
    Os valores são carregados automaticamente do arquivo '.env'
    na raiz do projeto. O Pydantic valida os tipos em tempo de execução.
    """

    # --- Informações da Aplicação ---
    app_name: str = "Financeiro API"
    app_version: str = "0.1.0"
    debug: bool = True

    # --- Banco de Dados ---
    # Por padrão usa SQLite local; troque pela URL do PostgreSQL em produção.
    database_url: str = "sqlite:///./financeiro.db"

    # --- Segurança (preparado para uso futuro com JWT) ---
    secret_key: str = "chave-desenvolvimento-local-troque-em-producao"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    class Config:
        # Arquivo de onde as variáveis serão lidas
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """
    Retorna as configurações da aplicação com cache.
    
    O decorator @lru_cache garante que o arquivo .env seja lido
    apenas uma vez durante toda a execução da aplicação.
    
    Returns:
        Settings: Instância das configurações validadas.
    """
    return Settings()
