import inspect
import re

import pytest

from spiceybun.measure_ngspice import Measure_ngspice
from spiceybun.ngspice import Ngspice
from spiceybun.xschem import Xschem

METHODS = [
    pytest.param(method, id=f"{cls.__name__}.{name}")
    for cls in (Ngspice, Measure_ngspice, Xschem)
    for name, method in vars(cls).items()
    if inspect.isfunction(method) and (name == "__init__" or not name.startswith("_"))
]


@pytest.mark.parametrize("method", METHODS)
def test_docstring_arguments_match_signature(method):
    parameters = list(inspect.signature(method).parameters.values())[1:]
    named = {p.name for p in parameters if p.kind is not p.VAR_KEYWORD}
    takes_kwargs = any(p.kind is p.VAR_KEYWORD for p in parameters)

    docstring = inspect.getdoc(method)
    assert docstring or not named, "no docstring"

    section = re.search(r"^Args:\n((?:[ \t]+.*\n?|\n)*)", docstring or "", re.MULTILINE)
    documented = (
        set(re.findall(r"^[ \t]+\**(\w+)(?: \(|:)", section[1], re.MULTILINE))
        if section
        else set()
    )

    assert named <= documented, "argument missing from the docstring"
    assert takes_kwargs or documented <= named, (
        "docstring names an argument that does not exist"
    )
