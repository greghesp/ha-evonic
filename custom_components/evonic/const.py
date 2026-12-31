from datetime import timedelta
import logging

DOMAIN = "evonic"
BRAND = "Evonic Fires"
LOGGER = logging.getLogger(__package__)
SCAN_INTERVAL = timedelta(seconds=30)
CONF_TEMPERATURE_OFFSET = "temperature_offset"
EFFECTS_REFRESH_INTERVAL = timedelta(hours=1)
