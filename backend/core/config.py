from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Environment & Logging
    environment: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str | None = None

    # Supabase Auth & Storage
    supabase_url: str | None = None
    supabase_jwt_secret: str | None = None
    supabase_publishable_key: str | None = None
    supabase_secret_key: str | None = None
    supabase_jwks_url: str | None = None
    supabase_storage_bucket: str = "product-images"

    # Upstash Redis (REST)
    upstash_redis_rest_url: str | None = None
    upstash_redis_rest_token: str | None = None

    # Razorpay (test mode by default)
    razorpay_key_id: str | None = None
    razorpay_key_secret: str | None = None
    razorpay_webhook_secret: str | None = None

    # Security & HTTP
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    guest_token_secret: str = "dev-guest-token-secret-change-in-prod"
    max_request_body_bytes: int = 2_097_152  # 2 MiB

    # Pricing & Checkout Config (all money in integer paise)
    free_shipping_threshold_paise: int = 49_900
    flat_shipping_fee_paise: int = 4_900
    cod_fee_paise: int = 2_900
    cod_max_order_paise: int = 500_000
    gst_inclusive: bool = True
    default_gst_rate: int = 18
    referral_reward_paise: int = 5_000

    # Recommendations / Optional LLM parser
    enable_llm_recommend: bool = False
    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
