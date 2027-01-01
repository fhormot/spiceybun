from itertools import product
from math import exp, pi
from subprocess import CompletedProcess

import pandas as pd
import pytest

from spiceybun.ngspice import Ngspice
from spiceybun.variable import Variable
from spiceybun.xschem import Xschem

DIVIDER = "V1 in 0 DC 1 AC 1\nR1 in out {r}\nR2 out 0 1k\n"
FILTER = "V1 in 0 DC 0 AC 1 PULSE(0 1 0 1p 1p 1 2)\nR1 in out 1k\nC1 out 0 1n\n"
WARM = "V1 in 0 DC 1 AC 1\nR1 in out {r} tc1=0.01\nR2 out 0 'load' tc1=0\n"

ANALYSES = {
    "op": (lambda n: n.add_op(), None),
    "dc": (lambda n: n.add_dc("V1", 0, 1, 0.5), "meas dc v FIND v(out) AT=1"),
    "ac": (lambda n: n.add_ac(1, 100, 5), "meas ac v FIND vm(out) AT=10"),
    "tran": (lambda n: n.add_transient(1e-5), "meas tran v FIND v(out) AT=5u"),
}


def simulation(tmp_path, circuit):
    netlist = tmp_path / "input.spice"
    netlist.write_text(circuit)

    ngspice = Ngspice(netlist)
    ngspice.set_output_path(tmp_path / "sim")
    ngspice.save_signal("V(out)")

    return ngspice


def last_value(path):
    return pd.read_csv(path, sep=r"\s+").iloc[-1, 1]


def test_operating_point_of_divider(tmp_path):
    ngspice = simulation(tmp_path, DIVIDER)
    ngspice.set_variable("r", "3k")
    ngspice.add_op()

    assert last_value(ngspice.run()["result_path"]) == pytest.approx(0.25)


def test_dc_sweep_of_divider(tmp_path):
    ngspice = simulation(tmp_path, DIVIDER)
    ngspice.set_variable("r", "1k")
    ngspice.add_dc("V1", 0, 2, 0.5)

    result = pd.read_csv(ngspice.run()["result_path"], sep=r"\s+")

    assert list(result.iloc[:, 0]) == pytest.approx([0, 0.5, 1, 1.5, 2])
    assert list(result.iloc[:, 1]) == pytest.approx([0, 0.25, 0.5, 0.75, 1])


def test_step_response_of_filter(tmp_path):
    ngspice = simulation(tmp_path, FILTER)
    ngspice.add_transient(5e-6, t_max=1e-8)
    ngspice.measure.explicit("meas tran v_tau FIND v(out) AT=1u")
    ngspice.run()

    value = ngspice.get_measurements()[0]["v_tau"][0]

    assert value == pytest.approx(1 - exp(-1), rel=1e-3)


def test_cutoff_frequency_of_filter(tmp_path):
    ngspice = simulation(tmp_path, FILTER)
    ngspice.add_ac(1e3, 1e7, 100)
    ngspice.measure.explicit("meas ac f_c WHEN vdb(out)=-3.0103 FALL=1")
    ngspice.run()

    value = ngspice.get_measurements()[0]["f_c"][0]

    assert value == pytest.approx(1 / (2 * pi * 1e3 * 1e-9), rel=1e-3)


@pytest.mark.parametrize("mc", [False, True])
@pytest.mark.parametrize("analysis", ANALYSES)
def test_every_combination_matches_its_conditions(tmp_path, analysis, mc):
    library = tmp_path / "corners.lib"
    library.write_text(
        ".lib slow\n.param load=3k\n.endl\n.lib fast\n.param load=1k\n.endl\n"
    )
    add, measure = ANALYSES[analysis]
    resistors, temperatures = [1000, 2000], [27, 127]

    ngspice = simulation(tmp_path, WARM)
    ngspice.add_library(str(library), ["slow", "fast"])
    ngspice.set_variable("r", resistors)
    ngspice.set_temperature(temperatures)
    add(ngspice)
    if measure:
        ngspice.measure.explicit(measure)

    output = ngspice.run(mc=mc, mc_runs=3)

    expected = {
        (corner, r, t): load / (load + r * (1 + 0.01 * (t - 27)))
        for (corner, load), r, t in product(
            {"slow": 3000, "fast": 1000}.items(), resistors, temperatures
        )
    }
    seen = {}
    for path, conditions in zip(
        output["result_path"], output["conditions"], strict=True
    ):
        key = tuple(
            next(v for k, v in conditions.items() if match(k))
            for match in (
                lambda k: "corners" in k,
                lambda k: k == "r",
                lambda k: "temp" in k,
            )
        )
        seen[key] = last_value(path)

    assert seen == pytest.approx(expected, rel=1e-4)

    if measure:
        for table in ngspice.get_measurements():
            assert len(table) == (3 if mc else 1)
            assert table["v"].nunique() == 1
        values = [table["v"][0] for table in ngspice.get_measurements()]
        assert values == pytest.approx(list(seen.values()), rel=1e-4)


def test_monte_carlo_seed_repeats_the_spread(tmp_path):
    def values(name, seed):
        folder = tmp_path / name
        folder.mkdir()
        ngspice = simulation(
            folder, "V1 in 0 1\nR1 in out 'agauss(1k, 100, 1)'\nR2 out 0 1k\n"
        )
        ngspice.add_transient(1e-5)
        ngspice.measure.explicit("meas tran v FIND v(out) AT=5u")
        ngspice.run(mc=True, mc_runs=5, seed=seed)
        return list(ngspice.get_measurements()[0]["v"])

    first = values("first", 1)

    assert len(set(first)) == 5
    assert values("again", 1) == first
    assert values("other", 2) != first


def test_signal_of_wrong_type_raises(tmp_path):
    with pytest.raises(TypeError, match="Signal must be"):
        simulation(tmp_path, FILTER).save_signal(1)


def test_missing_measurement_file_raises(tmp_path, monkeypatch):
    ngspice = simulation(tmp_path, FILTER)
    ngspice.add_transient(1e-5)
    ngspice.measure.explicit("meas tran v FIND v(out) AT=5u")
    monkeypatch.setattr(
        "spiceybun.ngspice.subprocess.run",
        lambda *args, **kwargs: CompletedProcess(args, 0, "", ""),
    )

    with pytest.raises(RuntimeError, match="wrote no measurements"):
        ngspice.run()


def test_xschem_failure_raises(tmp_path, monkeypatch):
    schematic = tmp_path / "input.sch"
    schematic.write_text("")
    fake = tmp_path / "bin" / "xschem"
    fake.parent.mkdir()
    fake.write_text("#!/bin/sh\nexit 3\n")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(fake.parent), prepend=":")

    with pytest.raises(RuntimeError, match="xschem failed with code 3"):
        Xschem(schematic).netlist(path=tmp_path)


def test_equation_definition():
    variable = Variable("gain", "equation")
    variable.set_value("2*r")

    assert variable.get_value_definition() == ".param gain='2*r'"


@pytest.mark.parametrize(
    "call",
    [
        lambda n: n.run(mc_run=5),
        lambda n: n.add_transient(1e-5, tstep=1e-7),
        lambda n: n.add_ac(1, 100, 5, sweep="lin"),
        lambda n: Xschem("input.sch").netlist(folder="sim"),
    ],
)
def test_misspelled_option_raises(tmp_path, call):
    with pytest.raises(TypeError, match="unexpected keyword"):
        call(simulation(tmp_path, DIVIDER))


def test_measurement_without_its_analysis_raises(tmp_path):
    ngspice = simulation(tmp_path, DIVIDER)
    ngspice.set_variable("r", 1000)
    ngspice.add_op()
    ngspice.measure.explicit("meas tran v FIND v(out) AT=5u")

    with pytest.raises(ValueError, match="v needs a tran analysis"):
        ngspice.run()

    assert not (tmp_path / "sim").exists()


def test_signal_list_with_other_types_raises(tmp_path):
    with pytest.raises(TypeError, match="Signal must be"):
        simulation(tmp_path, DIVIDER).save_signal(["V(in)", 1])


@pytest.mark.parametrize("statement", ["", "meas tran", "meas tran v"])
def test_incomplete_measurement_raises(tmp_path, statement):
    with pytest.raises(ValueError, match="incomplete measurement"):
        simulation(tmp_path, DIVIDER).measure.explicit(statement)


def without_analysis(ngspice):
    ngspice._analysis.clear()


def without_signal(ngspice):
    ngspice._plots.clear()


@pytest.mark.parametrize(
    "change, options, error, reason",
    [
        (without_analysis, {}, ValueError, "no analysis"),
        (without_signal, {}, ValueError, "no signal or measurement"),
        (lambda n: n.set_variable("r", ""), {}, ValueError, "no value set for r"),
        (lambda n: n.set_variable("r", [1, ""]), {}, ValueError, "no value set for r"),
        (lambda n: None, {"mc": True, "mc_runs": 0}, ValueError, "mc_runs must be"),
        (lambda n: None, {"mc": True, "mc_runs": 2.5}, ValueError, "mc_runs must be"),
        (lambda n: None, {"mc": True, "mc_runs": "5"}, ValueError, "mc_runs must be"),
        (lambda n: None, {"mc": True, "seed": "abc"}, ValueError, "seed must be"),
        (lambda n: None, {"mc": True, "seed": 0}, ValueError, "seed must be"),
        (
            lambda n: n.add_library("/nowhere/a.lib", "tt"),
            {},
            FileNotFoundError,
            "/nowhere/a.lib",
        ),
    ],
)
def test_wrong_setup_keeps_earlier_results(tmp_path, change, options, error, reason):
    ngspice = simulation(tmp_path, DIVIDER)
    ngspice.set_variable("r", 1000)
    ngspice.add_op()
    ngspice.run()
    change(ngspice)

    with pytest.raises(error, match=reason):
        ngspice.run(**options)

    assert (tmp_path / "sim" / "output.raw").exists()


def test_missing_spiceinit_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="nowhere"):
        simulation(tmp_path, DIVIDER).add_spiceinit(tmp_path / "nowhere")


@pytest.mark.parametrize("temperature", ["hot", "", None, float("nan"), [27, "hot"]])
def test_temperature_that_is_not_a_number_raises(tmp_path, temperature):
    with pytest.raises(ValueError, match="temperature must be a number"):
        simulation(tmp_path, DIVIDER).set_temperature(temperature)


@pytest.mark.parametrize("temperature", [27, -40.5, "80", ["-40", 125]])
def test_temperature_as_number_or_text_is_accepted(tmp_path, temperature):
    simulation(tmp_path, DIVIDER).set_temperature(temperature)


@pytest.mark.parametrize("n", [0, -1, 2.5])
def test_ac_points_below_one_or_broken_raise(tmp_path, n):
    with pytest.raises(ValueError, match="n must be a whole number"):
        simulation(tmp_path, FILTER).add_ac(1, 1e6, n)


@pytest.mark.parametrize(
    "f_start, f_stop", [(1e6, 1), (-1, 1e6), (1, float("nan")), (1, float("inf"))]
)
def test_ac_wrong_frequency_range_raises(tmp_path, f_start, f_stop):
    with pytest.raises(ValueError, match="f_start"):
        simulation(tmp_path, FILTER).add_ac(f_start, f_stop, 5)


def test_ac_single_frequency_is_accepted(tmp_path):
    assert simulation(tmp_path, FILTER).add_ac("1e3", 1e3, "1", type="lin")
