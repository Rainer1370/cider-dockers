#  Copyright (c) 2023. Sigray, Inc. All rights reserved.
#  This program is proprietary to Sigray, Inc. and its licensors and is protected by
#  applicable US and international intellectual property laws. This program uses third
#  party open source software. For more information, please view the included
#  LICENSE.md file or contact sales@sigray.com.

import sys
import traceback
from dataclasses import dataclass
from typing import Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot


# Source: https://www.pythonguis.com/tutorials/multithreading-pyqt-applications-qthreadpool/ # noqa
class WorkerSignals(QObject):
    """
    Defines the signals available from a running worker thread.

    Supported signals are:

    progress
        int indicating % progress

    error
        tuple (exctype, value, traceback.format_exc() )

    result
        object data returned from processing, anything

    finished
        Emitted when the

    """

    progress = Signal(int)
    error = Signal(tuple)
    result = Signal(object)
    finished = Signal()


class Worker(QRunnable):
    """
    Worker thread

    Inherits from QRunnable to handler worker thread setup, signals and wrap-up.

    :param fn: The function callback to run on this worker thread. Supplied args and
                     kwargs will be passed through to the runner.
    :param includeProgressSignal: If True, the worker will pass in a
        progressUpdatedSignal to fn. Otherwise, it won't.
    :param args: Arguments to pass to the callback function
    :param kwargs: Keywords to pass to the callback function

    """

    def __init__(self, fn, *args, includeProgressSignal: bool = False, **kwargs):
        super(Worker, self).__init__()

        # Store constructor arguments (re-used for processing)
        self.fn = fn
        self.args = args
        self.kwargs = kwargs

        self.signals = WorkerSignals()

        # Allow the thread to emit the progressUpdated signal without requiring the
        # worker object be passed into the function
        if includeProgressSignal:
            self.kwargs["progressUpdatedSignal"] = self.signals.progress

    @Slot()
    def run(self):
        """
        Initialise the runner function with passed args, kwargs.
        """

        # Retrieve args/kwargs here; and fire processing using them
        try:
            result = self.fn(*self.args, **self.kwargs)
        except Exception:
            traceback.print_exc()
            exctype, value = sys.exc_info()[:2]
            self.signals.error.emit((exctype, value, traceback.format_exc()))
        else:
            # Return the result of the processing
            self.signals.result.emit(result)
        finally:
            self.signals.finished.emit()  # Done


@dataclass
class WorkerArgs:
    worker: Worker
    finished_function: Callable[[], None]


class WorkerManager:
    """
    Manages workers and their threads, this was added to stop the worker objects from
    being garbage collected when falling out of scope. This doesn't happen often but
    this implementation eliminates the possibility.
    """

    def __init__(self):
        self._workers: list[WorkerArgs] = []
        self._thread_pool = QThreadPool()

    def add_worker(
        self,
        worker: Worker,
        finished_function: Callable[[], None],
    ) -> None:
        worker_args = WorkerArgs(worker, finished_function)

        worker.signals.finished.connect(
            lambda _worker_args=worker_args: self.remove_worker(_worker_args)
        )

        self._workers.append(worker_args)
        self._thread_pool.start(worker)

    def remove_worker(self, worker_args: WorkerArgs) -> None:
        worker_args.finished_function()
        self._workers.remove(worker_args)
