# ============================================================
# config_loader.py
# Load configuration from YAML files based on environment
# ============================================================

import yaml
import os
from pathlib import Path


def get_environment():
    """Get environment from multiple sources (in order of precedence):
    
    1. dbutils.widgets.get("environment") - Works for both:
       - Interactive widgets (created via dbutils.widgets.dropdown/text)
       - Job task parameters (passed as key-value pairs in job configuration)
    
    2. Environment variable ENVIRONMENT
    
    3. Default: "dev"
    """
    try:
        return dbutils.widgets.get("environment")
    except:
        return os.getenv("ENVIRONMENT", "dev")


def load_yaml_config(env):
    """Load YAML configuration file for the specified environment."""
    # Get the config directory (parent of src directory)
    current_dir = Path(__file__).parent
    config_dir = current_dir.parent / "config"
    config_file = config_dir / f"{env}.yml"
    
    if not config_file.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_file}"
        )
    
    with open(config_file, 'r') as f:
        return yaml.safe_load(f)


class Config:
    """Configuration class that loads from YAML and exposes values as attributes."""
    
    def __init__(self, env=None):
        if env is None:
            env = get_environment()
        
        self.env = env
        self._config = load_yaml_config(env)
        
        # Load all configuration values
        self.TABLE_NAME = self._config['table_name']
        
        # Thresholds
        thresholds = self._config['thresholds']
        self.NULL_THRESHOLD_PERCENT = thresholds['null_percentage']
        self.DUPLICATE_THRESHOLD_PERCENT = thresholds['duplicate_percentage']
        self.RECORDS_PER_MINUTE_THRESHOLD_PERCENT = thresholds['records_per_minute_percentage']
        self.INVALID_TIMESTAMP_THRESHOLD_PERCENT = thresholds['invalid_timestamp_percentage']
        self.LATE_RECORD_THRESHOLD_PERCENT = thresholds['late_record_percentage']
        self.RESCUED_DATA_THRESHOLD_PERCENT = thresholds['rescued_data_percentage']
        self.SENTINEL_THRESHOLD_PERCENT = thresholds['sentinel_percentage']
        
        # Event time settings
        self.EXPECTED_RECORDS_PER_MINUTE = self._config['expected_records_per_minute']
        self.LATE_THRESHOLD_HOURS = self._config['late_threshold_hours']
        
        # Constants (not in YAML - these remain hardcoded)
        self.RECORD_HASH_COLUMN = "_record_hash"
        self.EVENT_TIME_COLUMN = "event_time"
        self.INGEST_TIME_COLUMN = "_ingest_timestamp"
        self.INVALID_STRING_VALUES = ["NA", "N/A", ""]
        self.SENTINEL_VALUES = {
            "standpipe_pressure_psi": -999.25,
            "surface_rpm": 9999
        }
    
    def __repr__(self):
        return f"Config(env='{self.env}', table='{self.TABLE_NAME}')"


# Create a singleton instance that can be imported
# This will be initialized when the module is first imported
config = Config()
