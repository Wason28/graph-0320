import logging
import os
from datetime import datetime

log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "logs")
os.makedirs(log_dir, exist_ok=True)

log_file = os.path.join(log_dir, f"agent_{datetime.now().strftime('%Y%m%d')}.log")

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8', errors='backslashreplace'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("graph")
subgraphLogger = logging.getLogger("subgraph")
apiLogger = logging.getLogger("api")
toolsLogger = logging.getLogger("tools")
