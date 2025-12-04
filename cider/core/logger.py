import logging
import os
import sys
from datetime import date, timedelta
from logging.handlers import (
    RotatingFileHandler,
    TimedRotatingFileHandler,
    WatchedFileHandler,
)
from typing import Any, Callable, Dict, List, Type, Union

from cider.core.constants import PathConstants

formatter = logging.Formatter(
    "%(asctime)s - %(levelname)s: %(message)s", datefmt="%H:%M:%S"
)

constants = PathConstants()
logPath = constants._cider_root / ".logs"


def set_up_logger(
    source_file_name: str,
    level: int = logging.INFO,
    print_to_std_out: bool = True,
    stdout_log_level: int = logging.INFO,
    age_of_deletion=timedelta(weeks=4),
) -> None:
    if not logPath.exists():
        logPath.mkdir()

    __start_log(source_file_name, level, print_to_std_out, stdout_log_level)
    __clean_logs(source_file_name, age_of_deletion)


def __start_log(
    sourceFileName: str,
    level: int,
    printToStdOut: bool = False,
    stdoutLogLevel: int = logging.INFO,
) -> None:
    logFileName = os.path.join(logPath.absolute(), str(date.today()))
    fileExtension = ".log"
    fileFormatter = logging.Formatter(
        "%(asctime)s - %(levelname)s: %(process)d: %(threadName)s: %(name)s: %(message)s",  # noqa
        datefmt="%H:%M:%S",
    )

    logger = logging.getLogger()

    logging.getLogger("matplotlib").setLevel(logging.ERROR)
    logging.getLogger("PIL.PngImagePlugin").setLevel(logging.ERROR)

    # Set the overall logger level to the input level so debug messages will go to
    # the debug file
    logger.setLevel(level)

    # Create ordinary/main log file(s) for all runs
    main_log_level = max(level, logging.INFO)
    mainLogger = __get_handler(
        logging.FileHandler,
        arg=logFileName + fileExtension,
        level=main_log_level,
        handlerFormatter=fileFormatter,
    )
    logger.addHandler(mainLogger)

    # If requested level is logging.DEBUG, create a debug log file.
    if level == logging.DEBUG:
        debugLogger = __get_handler(
            logging.FileHandler,
            arg=logFileName + "_DEBUG" + fileExtension,
            level=logging.DEBUG,
            handlerFormatter=fileFormatter,
        )
        logger.addHandler(debugLogger)

    # Create an INFO level handler to send to stdout
    if printToStdOut:
        stdoutHandler = logging.StreamHandler(sys.stdout)
        stdoutHandler.setLevel(stdoutLogLevel)
        logger.addHandler(stdoutHandler)

    msg = "Starting Log for '{}'".format(sourceFileName)
    highlight = "*" * min(len(msg) + 2, 100)

    logger.info(highlight)
    logger.info(msg)
    logger.info(highlight)


def __clean_logs(sourceFileName: str, ageOfDeletion=timedelta(weeks=2)) -> None:
    logs = logPath.iterdir()

    for log in logs:
        if "DEBUG" in log.name:
            dateLogWasCreated = date.fromisoformat(log.name[:-10])
        else:
            dateLogWasCreated = date.fromisoformat(log.name[:-4])

        today = date.today()

        if today - dateLogWasCreated > ageOfDeletion:
            logging.info("Removing log: {}".format(log.name))
            os.remove(log)


def __get_handler(
    handlerType: Type[
        Union[
            WatchedFileHandler,
            logging.FileHandler,
            RotatingFileHandler,
            TimedRotatingFileHandler,
        ]
    ],
    arg: str,
    level: int,
    handlerFormatter: logging.Formatter = formatter,
):
    handler = handlerType(arg)
    handler.setLevel(level)
    handler.setFormatter(handlerFormatter)
    return handler


def log_exceptions(fun: Callable) -> Callable:
    logger = logging.getLogger()

    def wrapper(*args: List[Any], **kwargs: Dict[str, Any]):
        try:
            fun(*args, **kwargs)
        except Exception:
            logger.exception("Got an exception in function: {}".format(fun.__name__))

    return wrapper


if __name__ == "__main__":
    set_up_logger("test")
