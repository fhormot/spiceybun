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
