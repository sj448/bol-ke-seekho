from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Accepts either name in .env
    sarvam_api_key: str = Field(validation_alias=AliasChoices("SARVAM_API_KEY", "SARVAM_KEY"))
