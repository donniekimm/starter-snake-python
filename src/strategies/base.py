import typing
from abc import ABC, abstractmethod


class Strategy(ABC):
    @abstractmethod
    def choose_move(self, state: typing.Dict, deadline: float) -> str:
        ...
