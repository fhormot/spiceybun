import math
import os
from pathlib import Path

import pytest

from spiceybun.ngspice import Ngspice


@pytest.fixture
def get_file_path():
    test_dir = Path(__file__).parent

    return test_dir

@pytest.fixture
def set_env_var():
    original_pdk = os.environ.get("PDK")
    original_pdk_root = os.environ.get("PDK_ROOT")
    original_spiceinit = os.environ.get("SPICEINIT")    

    top_dir = Path(__file__).parent.parent
    path_pdk = top_dir / "ng-libs"
    path_spiceinit = path_pdk / "ihp-sg13g2" / "libs.tech" / "ngspice" / ".spiceinit"
    os.environ["PDK"] = "ihp-sg13g2"
    os.environ["PDK_ROOT"] = str(path_pdk)
    os.environ["SPICEINIT"] = str(path_spiceinit)

    yield

    # Restore the original value
    if original_pdk is None:
        os.environ.pop("PDK", None)
    else:
        os.environ["PDK"] = original_pdk

    if original_pdk_root is None:
        os.environ.pop("PDK_ROOT", None)
    else:
        os.environ["PDK_ROOT"] = original_pdk_root

    if original_spiceinit is None:
        os.environ.pop("SPICEINIT", None)
    else:
        os.environ["SPICEINIT"] = original_spiceinit

@pytest.fixture
def ngspice_basic():
    test_dir = Path(__file__).parent

    path_netlist = test_dir / "netlists" / "input_flat_variables.spice"

    return Ngspice(path_netlist)

@pytest.fixture
def ngspice_no_variables():
    test_dir = Path(__file__).parent

    path_netlist = test_dir / "netlists" / "input_flat_no_variables.spice"

    path = Path(__file__).parent
    path_output = path / "outputs" / "output_flat_variables"

    ngspice = Ngspice(path_netlist)
    ngspice.set_output_path(path_output)

    ngspice.add_transient(500e-9, t_step=10e-12)

    ngspice.save_signal_all(False)

    ngspice.save_signal('V(v_out)')
    ngspice.save_signal('V(v_in)')

    ngspice.measure.explicit('meas tran t_delay_l2h TRIG V(v_in) VAL=0.75 RISE=1 TARG V(v_out) VAL=0.75 RISE=1')
    ngspice.measure.explicit('meas tran t_delay_h2l TRIG V(v_in) VAL=0.75 FALL=1 TARG V(v_out) VAL=0.75 FALL=1')
    ngspice.measure.explicit('meas tran t_fail TRIG V(v_in) VAL=0.75 FALL=1 TARG V(v_out) VAL=1.75 FALL=1')

    return ngspice

@pytest.fixture
def ngspice():
    test_dir = Path(__file__).parent

    path_netlist = test_dir / "netlists" / "input_flat_variables.spice"

    path = Path(__file__).parent
    path_output = path / "outputs" / "output_flat_variables"

    ngspice = Ngspice(path_netlist)
    ngspice.set_output_path(path_output)

    ngspice.add_transient(500e-9, t_step=10e-12)

    ngspice.save_signal_all(False)

    ngspice.save_signal('V(v_out)')
    ngspice.save_signal('V(v_in)')

    ngspice.set_variable('v_vdd', '1.5')
    ngspice.set_variable('t_edge', '500e-12')
    ngspice.set_variable('c_load', '1e-15')

    ngspice.measure.explicit('meas tran t_delay_l2h TRIG V(v_in) VAL=0.75 RISE=1 TARG V(v_out) VAL=0.75 RISE=1')
    ngspice.measure.explicit('meas tran t_delay_h2l TRIG V(v_in) VAL=0.75 FALL=1 TARG V(v_out) VAL=0.75 FALL=1')
    ngspice.measure.explicit('meas tran t_fail TRIG V(v_in) VAL=0.75 FALL=1 TARG V(v_out) VAL=1.75 FALL=1')

    return ngspice

@pytest.fixture
def ngspice_no_variables_lib(set_env_var):
    test_dir = Path(__file__).parent

    path_netlist = test_dir / "netlists" / "input_subckt_lib_no_variables.spice"

    path = Path(__file__).parent
    path_output = path / "outputs" / "output_subckt_lib_no_variables"

    ngspice = Ngspice(path_netlist)
    ngspice.set_output_path(path_output)

    ngspice.add_spiceinit(os.environ.get("SPICEINIT"))
    path_library = "cornerMOSlv.lib" 
    ngspice.add_library(path_library, section='mos_tt_stat')

    ngspice.add_transient(2e-3, t_step=1e-9, t_max=1e-6)

    ngspice.save_signal('V(v_out)')
    ngspice.save_signal('V(v_in)')

    ngspice.measure.explicit('meas tran v_th_l2h FIND V(v_in) WHEN V(v_out)=0.75 RISE=1')
    ngspice.measure.explicit('meas tran v_th_h2l FIND V(v_in) WHEN V(v_out)=0.75 FALL=1')

    ngspice.save_signal_all(False)

    return ngspice

@pytest.fixture
def ngspice_variables_lib(set_env_var):
    test_dir = Path(__file__).parent

    path_netlist = test_dir / "netlists" / "input_subckt_lib_variables.spice"

    path = Path(__file__).parent
    path_output = path / "outputs" / "output_subckt_lib_variables"

    ngspice = Ngspice(path_netlist)
    ngspice.set_output_path(path_output)

    ngspice.add_spiceinit(os.environ.get("SPICEINIT"))
    path_library = "cornerMOSlv.lib" 
    ngspice.add_library(path_library, section='mos_tt_stat')

    ngspice.add_transient(2e-3, t_step=1e-9, t_max=1e-6)

    ngspice.save_signal('V(v_out)')
    ngspice.save_signal('V(v_in)')

    ngspice.measure.explicit('meas tran v_th_l2h FIND V(v_in) WHEN V(v_out)=0.75 RISE=1')
    ngspice.measure.explicit('meas tran v_th_h2l FIND V(v_in) WHEN V(v_out)=0.75 FALL=1')

    ngspice.save_signal_all(False)

    return ngspice

def test_netlist_doesnt_exist():
    with pytest.raises(ValueError):
        Ngspice("")

    with pytest.raises(FileNotFoundError):
        Ngspice("nonexistent.spice")

def test_include(ngspice_basic):
    path = 'foo.sp'
    expected_include = f'.include {path}'

    assert ngspice_basic._include(path) == expected_include
    assert ngspice_basic._netlist[-1] == expected_include

def test_variable_change(ngspice_basic):
    set_variables_1 = ['', '1e-15', '1.5']
    set_variables_2 = ['', '1e-15', ['1.35', '1.65']]

    # Check 1: Variables are empty by default
    variables = ngspice_basic.get_variables()

    for idx, variable in enumerate(variables):
        key, value = variable['name'], variable['value']

        assert value == ''
        ngspice_basic.set_variable(key, set_variables_1[idx])

    # Check 2: Variables are set to the first set of values
    variables = ngspice_basic.get_variables()

    for idx, variable in enumerate(variables):
        key, value = variable['name'], variable['value']

        assert value == set_variables_1[idx]
        ngspice_basic.set_variable(key, set_variables_2[idx])

    # Check 3: Variables are changed to the second set of values
    variables = ngspice_basic.get_variables()

    for idx, variable in enumerate(variables):
        key, value = variable['name'], variable['value']
    
        assert value == set_variables_2[idx]

def test_library_change(ngspice_basic):
    section_1 = 'mos_tt'
    section_2 = 'mos_ff'

    ngspice_basic.add_library('cornerMOSlv.lib', section=section_1)

    libraries = ngspice_basic._libraries[0]
    assert libraries.get_name() == 'cornerMOSlv.lib'
    assert libraries.get_value() == section_1

    ngspice_basic.add_library('cornerMOSlv.lib', section=section_2)
    assert libraries.get_name() == 'cornerMOSlv.lib'
    assert libraries.get_value() == section_2

def test_read_dut_netlist(ngspice_basic):
    ngspice_basic._read_dut_nelist()

    assert len(ngspice_basic._netlist_dut) > 0

    variables = ngspice_basic.get_variables()

    assert len(variables) == 3

def test_get_sim_output_before_run(ngspice_basic):
    results = ngspice_basic.get_sim_output()

    assert results == {}

def test_get_measurements_before_run(ngspice_basic):
    results = ngspice_basic.get_measurements()

    assert results == []

def test_set_output_path(ngspice_basic):
    path_new = Path(__file__).parent

    path_old = ngspice_basic._output_path

    ngspice_basic.set_output_path(path_new)

    assert ngspice_basic._output_path == path_new
    assert ngspice_basic._output_path != path_old

def test_write_netlist(ngspice_basic):
    t_step = '1e-11'
    t_stop =' 500e-9'
    t_start = '0'
    t_max = '100e-12'

    path = Path(__file__).parent
    path_output = path / "outputs" / "output_flat_variables"

    ngspice_basic.set_output_path(path_output)

    # Verify the output folder exists
    # Run command is supposed to verify the output folder
    if not os.path.exists(path_output):
            os.makedirs(path_output)

    statement = ngspice_basic.add_transient(t_stop, t_step=t_step)
    assert len(ngspice_basic._analysis) == 1

    # Test that every call overwrites the previous transient statement
    t_stop =' 500e-9'

    statement = ngspice_basic.add_transient(t_stop, t_step=t_step, t_start=t_start, t_max=t_max)
    assert len(ngspice_basic._analysis) == 1

    # assert statement == f'tran {t_step} {t_stop} {t_start} {t_max}'
    statement_pieces = statement.split()[1:]
    statement_pieces = [float(piece) for piece in statement_pieces]

    assert statement_pieces == [float(t_step), float(t_stop), float(t_start), float(t_max)]

    ngspice_basic._write_netlist()

def test_run_single_no_variables(ngspice_no_variables):
    output = ngspice_no_variables.run()

    assert output != {}
    assert output['returncode'] == 0
    assert output['stdout'] != ''
    assert output['stderr'] == ''

    measurements = ngspice_no_variables.get_measurements()

    assert measurements != []
    assert len(measurements) == 1

    measurement =  measurements[0]
    assert list(measurement.columns.values) == ['t_delay_l2h', 't_delay_h2l', 't_fail']

    rc_delay = math.log(2) * 10e3 * 1e-12
    assert measurement['t_delay_l2h'][0] == pytest.approx(rc_delay, rel=0.02)
    assert measurement['t_delay_h2l'][0] == pytest.approx(rc_delay, rel=0.02)
    assert math.isnan(measurement['t_fail'][0])

def test_run_twice(ngspice_no_variables):
    ngspice_no_variables.run()
    netlist = list(ngspice_no_variables._netlist)
    ngspice_no_variables.run()

    assert ngspice_no_variables._netlist == netlist

def test_set_unknown_variable(ngspice_basic):
    with pytest.raises(ValueError, match="'v_vddd'.*c_load"):
        ngspice_basic.set_variable('v_vddd', 1.5)

def test_run_single_variables(ngspice, get_file_path):
    path_output = get_file_path / "outputs" / "output_single_variables"

    ngspice.set_output_path(path_output)

    output = ngspice.run()

    assert output != {}
    assert output['returncode'] == 0
    assert output['stdout'] != ''
    assert output['stderr'] == ''

def test_run_mc(ngspice_no_variables_lib, get_file_path):
    path_output = get_file_path / "outputs" / "output_subckt_lib_no_variables_mc"

    ngspice_no_variables_lib.set_output_path(path_output)

    mc_runs = 20
    output = ngspice_no_variables_lib.run(mc=True, mc_runs=mc_runs)

    assert output != {}
    assert output['returncode'] == 0
    assert output['stdout'] != ''
    assert output['stderr'] == ''

    measurements = ngspice_no_variables_lib.get_measurements()
    assert measurements != []
    assert len(measurements) == 1

    measurement =  measurements[0]
    assert list(measurement.columns.values) == ['v_th_l2h', 'v_th_h2l']
    assert len(measurement) == mc_runs

def test_run_sweep(ngspice, get_file_path):
    path_output = get_file_path / "outputs" / "output_subckt_lib_no_variables_sweep"

    ngspice.set_output_path(path_output)
    ngspice.set_variable('v_vdd', ['1.35', '1.65'])

    output = ngspice.run()

    assert type(output) is dict

    assert output != {}
    assert output['returncode'] == [0, 0]
    assert output['stdout'] != ['', '']
    assert output['stderr'] == ['', '']

    measurements = ngspice.get_measurements()
    assert measurements != []
    assert len(measurements) == 2

def test_run_lib_sweep(ngspice_no_variables_lib, get_file_path):
    path_output = get_file_path / "outputs" / "output_subckt_lib_no_variables_process"

    ngspice_no_variables_lib.set_output_path(path_output)
    ngspice_no_variables_lib.add_library('cornerMOSlv.lib', section=['mos_tt', 'mos_ss'])

    output = ngspice_no_variables_lib.run()

    assert type(output) is dict

    assert output != {}
    assert output['returncode'] == [0, 0]
    assert output['stdout'] != ['', '']
    assert output['stderr'] == ['', '']

    measurements = ngspice_no_variables_lib.get_measurements()
    assert measurements != []
    assert len(measurements) == 2

def test_run_no_variables_lib(ngspice_no_variables_lib, get_file_path):
    path_output = get_file_path / "outputs" / "output_subckt_lib_no_variables_mc"

    ngspice_no_variables_lib.set_output_path(path_output)

    output = ngspice_no_variables_lib.run()

    assert output != {}
    assert output['returncode'] == 0
    assert output['stdout'] != ''
    assert output['stderr'] == ''

def test_run_temperature(ngspice, get_file_path):
    path_output = get_file_path / "outputs" / "output_subckt_lib_no_variables_temperature"

    ngspice.set_output_path(path_output)
    ngspice.set_temperature('80')

    output = ngspice.run()

    assert type(output) is dict

    assert output != {}
    assert output['returncode'] == 0
    assert output['stdout'] != ''
    assert output['stderr'] == ''

def test_run_temperature_sweep(ngspice_no_variables_lib, get_file_path):
    path_output = get_file_path / "outputs" / "output_subckt_lib_no_variables_process"

    ngspice_no_variables_lib.set_output_path(path_output)
    ngspice_no_variables_lib.set_temperature(['27', '80'])

    output = ngspice_no_variables_lib.run()

    assert type(output) is dict

    assert output != {}
    assert output['returncode'] == [0, 0]
    assert output['stdout'] != ['', '']
    assert output['stderr'] == ['', '']

    measurements = ngspice_no_variables_lib.get_measurements()
    assert measurements != []
    assert len(measurements) == 2

def test_run_sweep_pvt(ngspice_variables_lib, get_file_path):
    path_output = get_file_path / "outputs" / "output_subckt_lib_variables_pvt"

    ngspice_variables_lib.set_output_path(path_output)
    ngspice_variables_lib.add_library('cornerMOSlv.lib', section=['mos_tt', 'mos_ss'])
    ngspice_variables_lib.set_temperature(['27', '80'])
    ngspice_variables_lib.set_variable('v_vdd', ['1.35', '1.65'])

    output = ngspice_variables_lib.run()

    assert type(output) is dict

    assert output != {}
    assert output['returncode'] == [0, 0, 0, 0, 0, 0, 0, 0]
    assert output['stdout'] != ['', '', '', '', '', '', '', '']
    assert output['stderr'] == ['', '', '', '', '', '', '', ''] 

    measurements = ngspice_variables_lib.get_measurements()
    assert measurements != []
    assert len(measurements) == 8

def test_ac_nom():
    test_dir = Path(__file__).parent

    path_netlist = test_dir / "netlists" / "input_flat_ac.spice"
    path_output = test_dir / "outputs" / "output_flat_ac"

    ngspice = Ngspice(path_netlist)
    ngspice.set_output_path(path_output)

    ngspice.add_ac(1, 1e12, 101)

    ngspice.save_signal_all(False)

    ngspice.save_signal('V(v_out)')
    ngspice.save_signal('V(v_in)')

    ngspice.measure.explicit('meas ac gain_dc FIND vdb(v_out) AT=1')
    ngspice.measure.explicit('meas ac freq_unity WHEN vdb(v_out)=0 CROSS=1')

    ngspice.run()

    measurement = ngspice.get_measurements()[0]

    corner = 1 / (2 * math.pi * 1e6 * 1e-12)
    assert measurement['gain_dc'][0] == pytest.approx(100, rel=1e-3)
    assert measurement['freq_unity'][0] == pytest.approx(10e4 * corner, rel=1e-3)
