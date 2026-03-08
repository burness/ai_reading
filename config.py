import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'

    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    OPENAI_MODEL = os.environ.get('OPENAI_MODEL') or 'gpt-4'
    OPENAI_BASE_URL = os.environ.get('OPENAI_BASE_URL')  # Support for custom API endpoints like SiliconFlow
    
    DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
    LOGS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
    PAPERS_DIR = os.path.join(DATA_DIR, 'papers')
    DATABASE_PATH = os.path.join(DATA_DIR, 'papers.db')
    DB_PATH = DATABASE_PATH
    TRANSLATED_DIR = os.path.join(DATA_DIR, 'translations')
    SUMMARIES_DIR = os.path.join(DATA_DIR, 'summaries')
    
    MAX_PAPERS_PER_SEARCH = int(os.environ.get('MAX_PAPERS_PER_SEARCH') or 10)
    MAX_PDF_SIZE_MB = int(os.environ.get('MAX_PDF_SIZE_MB') or 50)
    
    FLASK_ENV = os.environ.get('FLASK_ENV') or 'development'
    FLASK_DEBUG = os.environ.get('FLASK_DEBUG') or 'True'
    
    @staticmethod
    def init_app():
        os.makedirs(Config.DATA_DIR, exist_ok=True)
        os.makedirs(Config.LOGS_DIR, exist_ok=True)
        os.makedirs(Config.PAPERS_DIR, exist_ok=True)
        os.makedirs(Config.TRANSLATED_DIR, exist_ok=True)
        os.makedirs(Config.SUMMARIES_DIR, exist_ok=True)
