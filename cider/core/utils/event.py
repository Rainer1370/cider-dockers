from typing import Callable


class Event:
    """
    Event class that allows for subscribing and notifying callbacks
    """

    def __init__(self):
        self._subscribers = []

    def subscribe(self, callback: Callable[..., None]) -> None:
        """
        Subscribes a callback to the listener to be called when the listener is notified
        :param callback: A function to be called when the listener is notified
        """
        self._subscribers.append(callback)

    def unsubscribe(self, callback: Callable[..., None]) -> None:
        """
        Unsubscribes a callback from the listener
        :param callback: The callback to be removed from the listener
        """
        self._subscribers.remove(callback)

    def notify(self, *args, **kwargs) -> None:
        """
        Calls all the subscribed callbacks with the given arguments
        :param args: The arguments to be passed to the subscribed callbacks
        :param kwargs: The keyword arguments to be passed to the subscribed callbacks
        """
        for subscriber in self._subscribers:
            subscriber(*args, **kwargs)
