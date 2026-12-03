"""One model per topic. Add a new topic = add a file here and list it below."""
from .base import (DATA, ERROR, OK, OVERFLOW, OVERWRITTEN, UNDERFLOW, UNTOUCHED, WARNING,
                   Cell, Crash, Event, Field, Grid, MapRow, ModelError, Result, Status,
                   TopicModel)
from .integer_model import IntegerModel
from .string_model import StringModel

MODELS = [StringModel(), IntegerModel()]      # the order of the topic list


def get_model(name: str) -> TopicModel:
    for model in MODELS:
        if model.name == name:
            return model
    raise KeyError(f"Unknown topic: {name}")