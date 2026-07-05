import logging
import os
import colorlog
from logging.handlers import RotatingFileHandler
from datetime import datetime
from config import CONFIG

# ---------------------------- 新增：自定义 Logger 类 ----------------------------
class SkipModuleLogger(logging.Logger):
    """
    重写 findCaller，自动跳过封装模块（writelog.py）中的调用帧，
    直接定位到真正的业务代码位置。
    """
    def findCaller(self, stack_info=False, a=1):
        f = logging.currentframe()
        if f is not None: f = f.f_back 
        if f is not None: f = f.f_back
        if f is not None: f = f.f_back
        # 向上遍历，跳过所有属于 writelog.py 的帧
        while f and f.f_code.co_filename.endswith('writelog.py'):
            f = f.f_back
        if f:
            co = f.f_code
            sinfo = None
            if stack_info != False:
                sinfo = stack_info()  # type: ignore # 保留 stack_info 支持
            return (co.co_filename, f.f_lineno, co.co_name, sinfo)
        return ("<unknown>", 0, "<unknown>", None)

# 设置自定义 Logger 为默认 Logger 类（后续 getLogger 都会使用它）
logging.setLoggerClass(SkipModuleLogger)
# ------------------------------------------------------------------------------

cur_path = os.path.dirname(os.path.realpath(__file__))
log_path = os.path.join(os.path.dirname(cur_path), 'logs')
if not os.path.exists(log_path):
    os.mkdir(log_path)

log_colors_config = {
    'DEBUG': 'white',
    'INFO': 'cyan',
    'WARNING': 'yellow',
    'ERROR': 'red',
    'CRITICAL': 'bold_red',
}

default_formats = {
    'color_format': '%(log_color)s%(asctime)s-%(name)s-%(filename)s:%(lineno)d-%(funcName)s-%(levelname)s-[日志信息]: %(message)s',
    'log_format': '%(asctime)s-%(name)s-%(filename)s:%(lineno)d-%(funcName)s-%(levelname)s-[日志信息]: %(message)s'
}


class HandleLog:
    def __init__(self, enter_name):
        self.__now_time = datetime.now().strftime('%Y-%m-%d')
        self.__all_log_path = os.path.join(log_path, self.__now_time + "-all" + ".log")
        self.__error_log_path = os.path.join(log_path, self.__now_time + "-error" + ".log")
        # 使用独立名字的 logger，避免污染根 logger，且自动使用 SkipModuleLogger 类
        self.__logger = logging.getLogger("HandleLog")
        self.__logger.setLevel(logging.DEBUG if CONFIG.enable_debug else logging.INFO)

    @staticmethod
    def __init_logger_handler(log_path):
        return RotatingFileHandler(filename=log_path, maxBytes=1 * 1024 * 1024, backupCount=4, encoding='utf-8')

    @staticmethod
    def __init_console_handle():
        return colorlog.StreamHandler()

    def __set_log_handler(self, logger_handler, level=logging.DEBUG):
        logger_handler.setLevel(level)
        self.__logger.addHandler(logger_handler)

    def __set_color_handle(self, console_handle):
        console_handle.setLevel(logging.DEBUG)
        self.__logger.addHandler(console_handle)

    @staticmethod
    def __set_color_formatter(console_handle, color_config):
        formatter = colorlog.ColoredFormatter(default_formats["color_format"], log_colors=color_config)
        console_handle.setFormatter(formatter)

    @staticmethod
    def __set_log_formatter(file_handler):
        formatter = logging.Formatter(default_formats["log_format"], datefmt='%a, %d %b %Y %H:%M:%S')
        file_handler.setFormatter(formatter)

    @staticmethod
    def __close_handler(file_handler):
        file_handler.close()

    def __console(self, level: str, message: str, exc_info=False, extra={}, stack_info=False):
        # 每次调用临时创建 handler
        all_logger_handler = self.__init_logger_handler(self.__all_log_path)
        error_logger_handler = self.__init_logger_handler(self.__error_log_path)
        console_handle = self.__init_console_handle()

        self.__set_log_formatter(all_logger_handler)
        self.__set_log_formatter(error_logger_handler)
        self.__set_color_formatter(console_handle, log_colors_config)

        self.__set_log_handler(all_logger_handler)
        self.__set_log_handler(error_logger_handler, level=logging.ERROR)
        self.__set_color_handle(console_handle)

        # 现在 findCaller 会自动跳过 writelog.py，无需 stacklevel 参数
        if level == 'info':
            self.__logger.info(message)
        elif level == 'debug':
            self.__logger.debug(message)
        elif level == 'warning':
            self.__logger.warning(message)
        elif level == 'error':
            self.__logger.error(message, exc_info=exc_info, extra=extra, stack_info=stack_info)
        elif level == 'critical':
            self.__logger.critical(message, exc_info=exc_info, extra=extra, stack_info=stack_info)

        # 移除临时 handler，避免重复
        self.__logger.removeHandler(all_logger_handler)
        self.__logger.removeHandler(error_logger_handler)
        self.__logger.removeHandler(console_handle)

        self.__close_handler(all_logger_handler)
        self.__close_handler(error_logger_handler)

    def debug(self, message):
        self.__console('debug', message)

    def info(self, message):
        self.__console('info', message)

    def warning(self, message):
        self.__console('warning', message)

    def error(self, message, exc_info=False, extra={}, stack_info=False):
        self.__console('error', message, exc_info=exc_info, extra=extra, stack_info=stack_info)

    def critical(self, message, exc_info=False, extra={}, stack_info=False):
        self.__console('critical', message, exc_info=exc_info, extra=extra, stack_info=stack_info)




if __name__ == '__main__':
    log = HandleLog(__name__)
    log.info("这是日志信息")
    log.debug("这是debug信息")
    log.warning("这是警告信息")
    log.error("这是错误日志信息")
    log.critical("这是严重级别信息")