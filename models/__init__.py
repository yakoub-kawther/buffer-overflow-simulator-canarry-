"""One model per topic. Add a new topic = add a file here and list it below."""
from .base import (DATA, ERROR, OK, OVERFLOW, OVERWRITTEN, UNDERFLOW, UNTOUCHED, WARNING,
                   Cell, Crash, Event, Field, Grid, MapRow, ModelError, Result, Status,
                   TopicModel)
from .array_model import ArrayModel
from .float_model import FloatModel
from .integer_model import IntegerModel
from .list_model import ListModel
from .matrix_model import MatrixModel
from .memory_model import MemoryModel
from .stack_model import StackModel
from .string_model import StringModel

MODELS = [StringModel(), IntegerModel(), FloatModel(), ArrayModel(), MatrixModel(), ListModel(), StackModel(), MemoryModel()]      # the order of the topic list


def get_model(name: str) -> TopicModel:
    for model in MODELS:
        if model.name == name:
            return model
    raise KeyError(f"Unknown topic: {name}")