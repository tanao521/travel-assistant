import logging
import sys
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            logging.StreamHandler(sys.stdout),#输出到控制台
            # logging.Formatter(LOG_FORMAT)   #如果需要存到文件可以开启
        ]
    )

#创建一个全局的logger实例
logger = logging.getLogger("travel_assistant")