"""The only file the interface needs.

    from engine.api import prepare, list_topics, run

    prepare()                  compile every program (call once at start)
    list_topics()              the topics and the input fields of each (to build the form)
    run(topic, inputs)         run one topic and get a Result (models/base.py)

run() never raises for a normal problem (bad input, compile error, crash, timeout):
it returns a Result whose status.level is "error" and whose status.title (and notes) say why.
Run the interface from the project folder so that 'models' and 'engine' can be imported.
"""
from typing import Optional

from models import ERROR, MODELS, Grid, ModelError, Result, Status, get_model

from . import compiler, config, explain, parser, runner
from .compiler import CompileError


def prepare(force: bool = False) -> dict:
    """Compile every program. Returns {program: None} or {program: error message}."""
    report = {}
    for program in dict.fromkeys(model.program for model in MODELS):
        try:
            compiler.compile_program(program, force=force)
            report[program] = None
        except CompileError as error:
            report[program] = str(error)
    return report


def list_topics() -> list:
    """[{'name', 'title', 'fields': [{'name', 'label', 'kind', 'default', 'choices'}]}]"""
    return [model.describe() for model in MODELS]


def run(topic: str, inputs: Optional[dict] = None) -> Result:
    try:
        model = get_model(topic)
    except KeyError:
        raise ValueError(f"Unknown topic: {topic}") from None

    inputs = model.complete(inputs)

    errors = model.validate(inputs)
    if errors:
        return _error(model, inputs, explain.inputs_message(), notes=errors)

    try:
        path = compiler.compile_program(model.program)
    except CompileError as error:
        return _error(model, inputs, str(error))

    output = runner.run_program(path, model.args(inputs), timeout=config.RUN_TIMEOUT)

    if output.timed_out:
        return _error(model, inputs, explain.timeout_message(config.RUN_TIMEOUT), output=output)
    if output.return_code == 2:
        return _error(model, inputs, explain.usage_message(),
                      notes=[output.stderr.strip()], output=output)

    try:
        result = model.build(parser.parse_output(output.stdout), inputs)
    except ModelError as error:
        message = (explain.crashed_message(output.signal_name or f"exit code {output.return_code}")
                   if _crashed(output) else explain.unreadable_message())
        return _error(model, inputs, message, notes=[str(error)], output=output)
    except Exception as error:                      # a bug in a model must not close the window
        return _error(model, inputs, explain.internal_message(error), output=output)

    _attach(result, output)
    return result


def _crashed(output) -> bool:
    """True when the process did not end normally (exit code check)."""
    return output.signal_name is not None or output.return_code not in (0, None)


def _attach(result: Result, output) -> Result:
    """Add what the engine knows about the process: exit code, stderr, raw lines, crash."""
    result.return_code = output.return_code
    result.stderr = output.stderr.strip()
    result.raw_lines = output.stdout.splitlines()
    if output.signal_name:                           # killed by a signal / crash code
        result.crash = explain.crash_from(output.signal_name)
    elif _crashed(output):                           # any other non-zero exit code
        result.crash = explain.crash_from_exit_code(output.return_code)
    return result


def _error(model, inputs, message, notes=None, output=None) -> Result:
    result = Result(topic=model.name, inputs=inputs, status=Status(ERROR, message),
                    grid=Grid(cols=0, row_labels=[], cells=[]), map_headers=[], map_rows=[],
                    explanation="", notes=notes or [])
    return _attach(result, output) if output is not None else result