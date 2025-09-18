"""
Configuration management for the Market Analysis AI System
"""

import os
from typing import List, Optional
from pydantic import BaseSettings, Field
from cryptography.fernet import Fernet


class APIConfig(BaseSettings):
    """API configuration settings"""
    
    # Financial Data APIs
    yahoo_finance_enabled: bool = True
    fred_api_key: Optional[str] = Field(None, env="FRED_API_KEY")
    
    # AI APIs
    perplexity_api_key: Optional[str] = Field(None, env="PERPLEXITY_API_KEY")
    anthropic_api_key: Optional[str] = Field(None, env="ANTHROPIC_API_KEY")
    
    # Rate limiting
    api_request_delay: float = 1.0  # seconds between API calls
    max_retries: int = 3
    retry_delay: float = 30.0  # seconds


class DatabaseConfig(BaseSettings):
    """MongoDB configuration"""
    
    mongodb_url: str = Field("mongodb://localhost:27017/", env="MONGODB_URL")
    database_name: str = Field("market_analysis", env="DATABASE_NAME")
    
    # Collections
    market_data_collection: str = "market_data"
    research_reports_collection: str = "research_reports"
    final_analyses_collection: str = "final_analyses"
    email_logs_collection: str = "email_logs"
    
    # Connection settings
    connection_timeout: int = 30000  # milliseconds
    server_selection_timeout: int = 30000  # milliseconds


class EmailConfig(BaseSettings):
    """Email configuration"""
    
    smtp_server: str = Field(..., env="SMTP_SERVER")
    smtp_port: int = Field(587, env="SMTP_PORT")
    smtp_username: str = Field(..., env="SMTP_USERNAME")
    smtp_password: str = Field(..., env="SMTP_PASSWORD")
    smtp_use_tls: bool = Field(True, env="SMTP_USE_TLS")
    
    # Email settings
    from_email: str = Field(..., env="FROM_EMAIL")
    recipient_emails: List[str] = Field(..., env="RECIPIENT_EMAILS")
    
    # Backup SMTP (optional)
    backup_smtp_server: Optional[str] = Field(None, env="BACKUP_SMTP_SERVER")
    backup_smtp_port: Optional[int] = Field(None, env="BACKUP_SMTP_PORT")
    backup_smtp_username: Optional[str] = Field(None, env="BACKUP_SMTP_USERNAME")
    backup_smtp_password: Optional[str] = Field(None, env="BACKUP_SMTP_PASSWORD")


class ScheduleConfig(BaseSettings):
    """Scheduling configuration"""
    
    # Main execution time (UTC+1)
    execution_hour: int = 10
    execution_minute: int = 0
    timezone: str = "Europe/Berlin"  # UTC+1
    
    # Retry settings
    retry_interval_minutes: int = 30
    max_retry_attempts: int = 3
    
    # Weekend execution
    run_on_weekends: bool = False


class SecurityConfig(BaseSettings):
    """Security and encryption settings"""
    
    encryption_key: Optional[str] = Field(None, env="ENCRYPTION_KEY")
    
    def get_cipher(self) -> Fernet:
        """Get encryption cipher"""
        if not self.encryption_key:
            # Generate a new key if none exists
            self.encryption_key = Fernet.generate_key().decode()
        return Fernet(self.encryption_key.encode())
    
    def encrypt_password(self, password: str) -> str:
        """Encrypt a password"""
        cipher = self.get_cipher()
        return cipher.encrypt(password.encode()).decode()
    
    def decrypt_password(self, encrypted_password: str) -> str:
        """Decrypt a password"""
        cipher = self.get_cipher()
        return cipher.decrypt(encrypted_password.encode()).decode()


class LoggingConfig(BaseSettings):
    """Logging configuration"""
    
    log_level: str = Field("INFO", env="LOG_LEVEL")
    log_file: str = Field("logs/market_analysis.log", env="LOG_FILE")
    log_rotation: str = "1 day"
    log_retention: str = "30 days"
    
    # Performance monitoring
    enable_performance_tracking: bool = True
    prometheus_port: int = 8000


class AppConfig(BaseSettings):
    """Main application configuration"""
    
    # Component configurations
    api: APIConfig = APIConfig()
    database: DatabaseConfig = DatabaseConfig()
    email: EmailConfig = EmailConfig()
    schedule: ScheduleConfig = ScheduleConfig()
    security: SecurityConfig = SecurityConfig()
    logging: LoggingConfig = LoggingConfig()
    
    # Application settings
    app_name: str = "Market Analysis AI System"
    version: str = "1.0.0"
    debug: bool = Field(False, env="DEBUG")
    
    # Data processing
    cache_duration_hours: int = Field(1, env="CACHE_DURATION_HOURS")
    historical_data_days: int = Field(7, env="HISTORICAL_DATA_DAYS")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global configuration instance
config = AppConfig()


def validate_configuration() -> bool:
    """Validate that all required configuration is present"""
    errors = []
    
    # Check required API keys
    if not config.api.perplexity_api_key:
        errors.append("PERPLEXITY_API_KEY is required")
    
    if not config.api.anthropic_api_key:
        errors.append("ANTHROPIC_API_KEY is required")
    
    # Check email configuration
    if not config.email.smtp_server:
        errors.append("SMTP_SERVER is required")
    
    if not config.email.smtp_username:
        errors.append("SMTP_USERNAME is required")
    
    if not config.email.smtp_password:
        errors.append("SMTP_PASSWORD is required")
    
    if not config.email.from_email:
        errors.append("FROM_EMAIL is required")
    
    if not config.email.recipient_emails:
        errors.append("RECIPIENT_EMAILS is required")
    
    if errors:
        print("Configuration validation errors:")
        for error in errors:
            print(f"  - {error}")
        return False
    
    return True


if __name__ == "__main__":
    # Test configuration loading
    if validate_configuration():
        print("Configuration loaded successfully!")
        print(f"App: {config.app_name} v{config.version}")
        print(f"Database: {config.database.database_name}")
        print(f"Email recipients: {len(config.email.recipient_emails)}")
    else:
        print("Configuration validation failed!")