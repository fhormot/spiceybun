from pathlib import Path

import pytest

from spiceybun.ngspice import Ngspice
from spiceybun.xschem import Xschem

TESTS = Path(__file__).parent
NETLISTS = TESTS / "netlists"


def test_schematic_to_measurement(tmp_path):
    netlist = Xschem(TESTS / "xschem" / "xschem_tb_gain_ac.sch").netlist(path=tmp_path)["path"]

    ngspice = Ngspice(netlist)
    ngspice.set_output_path(tmp_path / "sim")
    ngspice.add_ac(1, 1e12, 101)
    ngspice.save_signal_all(False)
    ngspice.save_signal(["V(v_out)", "V(v_in)"])
    ngspice.measure.explicit("meas ac gain_dc FIND vdb(v_out) AT=1")
    ngspice.measure.explicit("meas ac never WHEN vdb(v_out)=1000 CROSS=1")
    ngspice.run()

    with pytest.warns(UserWarning, match="never has no value in 1 of 1 runs"):
        measurement = ngspice.get_measurements()[0]

    assert measurement["gain_dc"].notna().all()
    assert measurement["never"].isna().all()


def test_unknown_corner_gives_reason(tmp_path, monkeypatch):
    library = tmp_path / "models.lib"
    library.write_text(".lib good\n.param dummy=1\n.endl good\n")

    ngspice = Ngspice(NETLISTS / "input_flat_ac.spice")
    ngspice.set_output_path(tmp_path / "sim")
    ngspice.add_ac(1, 1e12, 101)
    ngspice.add_library(str(library), section="nosuch")

    with pytest.raises(RuntimeError, match="(?s)nosuch.*nosuch"):
        ngspice.run()


def test_results_carry_their_conditions(tmp_path):
    ngspice = Ngspice(NETLISTS / "input_flat_variables.spice")
    ngspice.set_output_path(tmp_path / "sim")
    ngspice.add_transient(500e-9, t_step=1e-9)
    ngspice.measure.explicit("meas tran v_max MAX V(v_in)")
    ngspice.set_temperature(["27", "80"])
    ngspice.set_variable("v_vdd", ["1.5"])
    ngspice.set_variable("t_edge", "500e-12")
    ngspice.set_variable("c_load", "1e-15")
    output = ngspice.run()

    fixed = {"v_vdd": "1.5", "t_edge": "500e-12", "c_load": "1e-15"}
    expected = [{**fixed, "temperature": "27"}, {**fixed, "temperature": "80"}]
    assert output["conditions"] == expected
    assert [m.attrs for m in ngspice.get_measurements()] == expected


@pytest.mark.filterwarnings("ignore:Spiceybun. never has no value")
def test_report_compares_measurements_with_limits(tmp_path):
    ngspice = Ngspice(NETLISTS / "input_flat_variables.spice")
    ngspice.set_output_path(tmp_path / "sim")
    ngspice.add_transient(500e-9, t_step=1e-9)
    ngspice.measure.explicit("meas tran v_max MAX V(v_in)", minimum=1.4, maximum=1.6)
    ngspice.measure.explicit("meas tran v_peak MAX V(v_in)", maximum=1.4)
    ngspice.measure.explicit("meas tran v_low MIN V(v_in)")
    ngspice.measure.explicit("meas tran never WHEN V(v_in)=1000 CROSS=1", maximum=1)
    ngspice.set_variable("v_vdd", ["1.2", "1.5"])
    ngspice.set_variable("t_edge", "500e-12")
    ngspice.set_variable("c_load", "1e-15")

    with pytest.raises(RuntimeError, match="0 of 0 runs"):
        ngspice.get_report()

    ngspice.run()
    report = ngspice.get_report()

    status = report.pivot(index="v_vdd", columns="measurement", values="status")
    assert status.loc["1.2"].to_dict() == {"v_max": "fail", "v_peak": "pass", "v_low": "no limit", "never": "fail"}
    assert status.loc["1.5"].to_dict() == {"v_max": "pass", "v_peak": "fail", "v_low": "no limit", "never": "fail"}

    Path(ngspice.get_sim_output()["measurement_path"][0]).unlink()
    with pytest.raises(RuntimeError, match="1 of 2 runs"):
        ngspice.get_report()


def test_empty_list_names_the_variable():
    ngspice = Ngspice(NETLISTS / "input_flat_variables.spice")

    with pytest.raises(ValueError, match="no values given for v_vdd"):
        ngspice.set_variable("v_vdd", [])

    with pytest.raises(ValueError, match="no values given for temperature"):
        ngspice.set_temperature([])


@pytest.mark.parametrize("save_all", [False, True])
@pytest.mark.parametrize("mc", [False, True])
def test_paths_with_spaces(tmp_path, mc, save_all):
    netlist = tmp_path / "my netlist.spice"
    netlist.write_text((NETLISTS / "input_flat_variables.spice").read_text())

    ngspice = Ngspice(netlist)
    ngspice.set_output_path(tmp_path / "My Sim")
    ngspice.add_transient(500e-9, t_step=1e-9)
    ngspice.save_signal_all(save_all)
    ngspice.save_signal(["V(v_in)"])
    ngspice.measure.explicit("meas tran v_max MAX V(v_in)", maximum=2)
    ngspice.set_variable("v_vdd", "1.2")
    ngspice.set_variable("t_edge", "500e-12")
    ngspice.set_variable("c_load", "1e-15")
    ngspice.run(mc=mc, mc_runs=2)

    assert (ngspice.get_report()["status"] == "pass").all()
    assert len(ngspice.get_measurements()[0]) == (2 if mc else 1)
    assert list((tmp_path / "My Sim").rglob("output.raw*"))
