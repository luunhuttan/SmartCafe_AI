import logging
import os
from pythonjsonlogger import jsonlogger
from datetime import datetime, timezone

# Ensure logs directory exists
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

LOG_FILE = os.path.join(LOG_DIR, 'smartcafe.log')

class CustomJsonFormatter(jsonlogger.JsonFormatter):
    def add_fields(self, log_record, record, message_dict):
        super(CustomJsonFormatter, self).add_fields(log_record, record, message_dict)
        
        # Ensure UTC timezone for timestamp (ISO 27001 - A.12.4.4 Clock synchronization)
        now = datetime.now(timezone.utc)
        log_record['@timestamp'] = now.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        
        log_record['level'] = record.levelname
        log_record['module'] = record.module
        
        # We will pass 'username' via extra parameter in log calls
        if 'username' not in log_record:
            log_record['username'] = 'system' # Default to system if not provided

def get_logger(name):
    logger = logging.getLogger(name)
    
    # Avoid adding handlers multiple times in Streamlit
    if not logger.handlers:
        logger.setLevel(logging.INFO)

        logHandler = logging.FileHandler(LOG_FILE)
        formatter = CustomJsonFormatter('%(message)s')
        logHandler.setFormatter(formatter)
        
        logger.addHandler(logHandler)
        
    return logger
