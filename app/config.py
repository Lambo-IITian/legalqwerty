import os
from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field
from azure.keyvault.secrets import SecretClient
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential
from dotenv import load_dotenv

# Load .env.local for local development
load_dotenv(".env.local")


def _load_from_keyvault(vault_url: str) -> dict:
    """
    Load all secrets from Azure Key Vault.
    Used only in production (ENVIRONMENT=production).
    """
    try:
        credential = ManagedIdentityCredential()
        client = SecretClient(vault_url=vault_url, credential=credential)

        secret_names = [
            "AZURE-OPENAI-KEY",
            "AZURE-OPENAI-ENDPOINT",
            "COSMOS-CONNECTION-STRING",
            "AZURE-STORAGE-CONNECTION-STRING",
            "AZURE-COMM-CONNECTION-STRING",
            "AZURE-SENDER-EMAIL",
            "CONTENT-SAFETY-KEY",
            "CONTENT-SAFETY-ENDPOINT",
            "DOC-INTELLIGENCE-KEY",
            "DOC-INTELLIGENCE-ENDPOINT",
            "B2C-TENANT-NAME",
            "B2C-CLIENT-ID",
            "B2C-CLIENT-SECRET",
            "B2C-POLICY-NAME",
            "BASE-URL",
            "APPINSIGHTS-KEY",
        ]

        secrets = {}
        for name in secret_names:
            secret = client.get_secret(name)
            env_key = name.replace("-", "_")
            secrets[env_key] = secret.value

        return secrets

    except Exception as e:
        raise RuntimeError(f"Failed to load secrets from Key Vault: {e}")


class Settings(BaseSettings):
    # ── App ──────────────────────────────────────────────
    ENVIRONMENT: str = Field(default="development")
    BASE_URL: str = Field(default="http://localhost:8000")

    # ── Azure OpenAI ─────────────────────────────────────
    AZURE_OPENAI_KEY: str = Field(default="")
    AZURE_OPENAI_ENDPOINT: str = Field(default="")
    AZURE_OPENAI_DEPLOYMENT_LARGE: str = Field(default="gpt-4o-legal")
    AZURE_OPENAI_DEPLOYMENT_SMALL: str = Field(default="gpt-4o-mini-fast")

    # ── Cosmos DB ─────────────────────────────────────────
    COSMOS_CONNECTION_STRING: str = Field(default="")
    COSMOS_DATABASE_NAME: str = Field(default="legalai-db")

    # ── Blob Storage ─────────────────────────────────────
    AZURE_STORAGE_CONNECTION_STRING: str = Field(default="")
    AZURE_STORAGE_ACCOUNT_NAME: str = Field(default="legalaiprodstore")

    # ── Communication Services ───────────────────────────
    AZURE_COMM_CONNECTION_STRING: str = Field(default="")
    AZURE_SENDER_EMAIL: str = Field(default="")

    # ── Content Safety ───────────────────────────────────
    CONTENT_SAFETY_KEY: str = Field(default="")
    CONTENT_SAFETY_ENDPOINT: str = Field(default="")

    # ── Document Intelligence ────────────────────────────
    DOC_INTELLIGENCE_KEY: str = Field(default="")
    DOC_INTELLIGENCE_ENDPOINT: str = Field(default="")

    # DELETE these fields from Settings class:
    # B2C_TENANT_NAME
    # B2C_CLIENT_ID  
    # B2C_CLIENT_SECRET
    # B2C_POLICY_NAME

    # ADD these instead:
    JWT_SECRET_KEY: str = Field(default="")
    JWT_ALGORITHM: str = Field(default="HS256")
    JWT_EXPIRE_HOURS: int = Field(default=72)
    OTP_EXPIRE_MINUTES: int = Field(default=10)

    # ── Key Vault ────────────────────────────────────────
    AZURE_KEYVAULT_URL: str = Field(default="")

    # ── Monitoring ───────────────────────────────────────
    APPINSIGHTS_INSTRUMENTATION_KEY: str = Field(default="")

    class Config:
        env_file = ".env.local"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """
    Returns settings. In production, overrides with Key Vault values.
    Cached — Key Vault is only hit once per app startup.
    """
    settings = Settings()

    if settings.ENVIRONMENT == "production" and settings.AZURE_KEYVAULT_URL:
        kv_secrets = _load_from_keyvault(settings.AZURE_KEYVAULT_URL)
        # Override settings with Key Vault values
        for key, value in kv_secrets.items():
            if hasattr(settings, key):
                object.__setattr__(settings, key, value)

    return settings


# Single import point used everywhere in the app
settings = get_settings()