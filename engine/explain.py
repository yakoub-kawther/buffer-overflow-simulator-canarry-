"""All the sentences of the engine that are not about one topic.
(The sentences of a topic are in its model.) Change the wording here."""
from models.base import Crash

SIGNAL_TEXT = {
    "SIGSEGV": "The system stopped the program because it used memory it does not own "
               "(segmentation fault).",
    "SIGABRT": "The program stopped itself on purpose, because a protection check failed.",
    "SIGBUS": "The system stopped the program because of an invalid memory access (bus error).",
    "SIGILL": "The system stopped the program because it tried to run an invalid instruction.",
    "SIGFPE": "The system stopped the program because of an arithmetic error.",
    "SIGTRAP": "The system stopped the program with a trap signal. The exact cause depends "
               "on what was overwritten.",
}

AFTER_OVERFLOW = ("This happens after the overflow: the extra data also damaged other memory. "
                  "What comes after an overflow is undefined, so only the lines printed "
                  "before the crash are reliable.")


def crash_from(signal_name: str) -> Crash:
    text = SIGNAL_TEXT.get(signal_name,
                           f"The system stopped the program with the signal {signal_name}.")
    note = "" if signal_name == "SIGABRT" else AFTER_OVERFLOW
    return Crash(signal=signal_name, text=text, note=note)


def inputs_message() -> str:
    return "Check your inputs."


def timeout_message(seconds) -> str:
    return f"The program did not finish within {seconds} seconds and was stopped."


def usage_message() -> str:
    return "The program refused these arguments."


def unreadable_message() -> str:
    return "The output of the program could not be understood."


def internal_message(error: Exception) -> str:
    return f"Internal error: {type(error).__name__}: {error}"