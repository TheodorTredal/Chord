import logging
import sys

# Define the date format and log format
DATE_FORMAT = "%d/%m %H:%M:%S"
FORMAT = (
    "\n%(asctime)s %(levelname)s %(filename)s:%(funcName)s:%(lineno)s \n  - %(message)s"
)


# Create and configure the logger
def init_logger():
    # Create a custom formatter
    formatter = logging.Formatter(fmt=FORMAT, datefmt=DATE_FORMAT)

    # Create a console handler that outputs to stdout
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # Get the root logger and configure it
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Remove any existing handlers to avoid duplicates
    logger.handlers.clear()

    # Add our console handler
    logger.addHandler(console_handler)

    return logger
