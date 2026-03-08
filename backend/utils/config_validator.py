import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class ConfigValidator:
    @staticmethod
    def validate_openai_config(api_key: Optional[str], model: Optional[str]) -> bool:
        if not api_key:
            logger.warning("OPENAI_API_KEY is not set. Translation features will not work.")
            return False
        
        if not api_key.startswith('sk-'):
            logger.warning("OPENAI_API_KEY format may be invalid. It should start with 'sk-'.")
        
        if model and model not in ['gpt-4', 'gpt-4-turbo', 'gpt-3.5-turbo']:
            logger.warning(f"Unusual OpenAI model specified: {model}")
        
        return True
    
    @staticmethod
    def validate_directory(path: str, create_if_missing: bool = True) -> bool:
        if not path:
            logger.error("Directory path is empty")
            return False
        
        if not os.path.exists(path):
            if create_if_missing:
                try:
                    os.makedirs(path, exist_ok=True)
                    logger.info(f"Created directory: {path}")
                    return True
                except Exception as e:
                    logger.error(f"Failed to create directory {path}: {str(e)}")
                    return False
            else:
                logger.error(f"Directory does not exist: {path}")
                return False
        
        if not os.path.isdir(path):
            logger.error(f"Path is not a directory: {path}")
            return False
        
        if not os.access(path, os.W_OK):
            logger.error(f"Directory is not writable: {path}")
            return False
        
        return True
    
    @staticmethod
    def validate_database_path(db_path: str) -> bool:
        if not db_path:
            logger.error("Database path is empty")
            return False
        
        if not db_path.endswith('.db'):
            logger.warning(f"Database path does not have .db extension: {db_path}")
        
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            try:
                os.makedirs(db_dir, exist_ok=True)
                logger.info(f"Created database directory: {db_dir}")
            except Exception as e:
                logger.error(f"Failed to create database directory {db_dir}: {str(e)}")
                return False
        
        return True
    
    @staticmethod
    def validate_positive_int(value: int, name: str) -> bool:
        if not isinstance(value, int):
            logger.error(f"{name} must be an integer, got {type(value)}")
            return False
        
        if value <= 0:
            logger.error(f"{name} must be positive, got {value}")
            return False
        
        return True
    
    @staticmethod
    def validate_flask_config(env: str, debug: str) -> bool:
        valid_envs = ['development', 'testing', 'production']
        if env not in valid_envs:
            logger.warning(f"Invalid FLASK_ENV: {env}. Should be one of {valid_envs}")
        
        if env == 'production' and debug.lower() == 'true':
            logger.warning("Debug mode should be False in production!")
        
        return True
    
    @staticmethod
    def validate_all(config) -> dict:
        results = {
            'valid': True,
            'warnings': [],
            'errors': []
        }
        
        if not ConfigValidator.validate_directory(config.DATA_DIR):
            results['errors'].append(f"Invalid DATA_DIR: {config.DATA_DIR}")
            results['valid'] = False
        
        if not ConfigValidator.validate_directory(config.LOGS_DIR):
            results['errors'].append(f"Invalid LOGS_DIR: {config.LOGS_DIR}")
            results['valid'] = False
        
        if not ConfigValidator.validate_directory(config.PAPERS_DIR):
            results['errors'].append(f"Invalid PAPERS_DIR: {config.PAPERS_DIR}")
            results['valid'] = False
        
        if not ConfigValidator.validate_database_path(config.DATABASE_PATH):
            results['errors'].append(f"Invalid DATABASE_PATH: {config.DATABASE_PATH}")
            results['valid'] = False
        
        if not ConfigValidator.validate_openai_config(config.OPENAI_API_KEY, config.OPENAI_MODEL):
            results['warnings'].append("OpenAI configuration is incomplete")
        
        if not ConfigValidator.validate_positive_int(config.MAX_PAPERS_PER_SEARCH, 'MAX_PAPERS_PER_SEARCH'):
            results['errors'].append("Invalid MAX_PAPERS_PER_SEARCH")
            results['valid'] = False
        
        if not ConfigValidator.validate_positive_int(config.MAX_PDF_SIZE_MB, 'MAX_PDF_SIZE_MB'):
            results['errors'].append("Invalid MAX_PDF_SIZE_MB")
            results['valid'] = False
        
        if not ConfigValidator.validate_flask_config(config.FLASK_ENV, config.FLASK_DEBUG):
            results['warnings'].append("Flask configuration may have issues")
        
        return results


def validate_config(config) -> bool:
    results = ConfigValidator.validate_all(config)
    
    if results['errors']:
        logger.error("Configuration validation failed:")
        for error in results['errors']:
            logger.error(f"  - {error}")
    
    if results['warnings']:
        logger.warning("Configuration warnings:")
        for warning in results['warnings']:
            logger.warning(f"  - {warning}")
    
    return results['valid']
