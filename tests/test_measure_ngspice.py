import pytest

from pathlib import Path

from spiceybun.measure_ngspice import Measure_ngspice

@pytest.fixture
def get_file_path():
        test_dir = Path(__file__).parent

        return test_dir

@pytest.fixture
def measure_ngspice():
        return Measure_ngspice()

def test_explicit(measure_ngspice):
        measure = 'measure tran delay1 TRIG v(out) VAL=0.5 RISE=1 TARG v(out) VAL=0.5 RISE=2'
        expected_measure = {
                "name": "delay1",
                "analysis": "tran",
                "measure": measure,
                "minimum": None,
                "maximum": None
        }

        assert measure_ngspice.explicit(measure) == measure
        assert measure_ngspice.get_measurements()[-1] == expected_measure

def test_explicit_limits(measure_ngspice):
        measure = 'meas tran v_max MAX V(v_out)'

        measure_ngspice.explicit(measure, minimum="1.2", maximum=1.5)
        assert measure_ngspice.get_measurements()[-1]["minimum"] == 1.2
        assert measure_ngspice.get_measurements()[-1]["maximum"] == 1.5

        with pytest.raises(ValueError, match="above maximum"):
                measure_ngspice.explicit(measure, minimum=2, maximum=1)

        with pytest.raises(ValueError):
                measure_ngspice.explicit(measure, maximum="500 ps")

def test_explicit_repeated_name(measure_ngspice):
        measure_ngspice.explicit('meas tran v_peak MAX V(v_out)')

        with pytest.raises(ValueError, match="V_PEAK already exists"):
                measure_ngspice.explicit('meas tran V_PEAK MIN V(v_out)')

def test_process_measure(measure_ngspice, get_file_path):
        path = get_file_path / "rawfiles" / "meas_single_2_columns.raw"

        output = measure_ngspice.process_measure(path)

        assert not output.empty
        assert list(output.columns) == ['t_delay_l2h', 't_delay_h2l']
        assert len(output) == 1

def test_process_measure_mc(measure_ngspice, get_file_path):
        path = get_file_path / "rawfiles" / "meas_mc_20_samples_2_columns.raw"

        output = measure_ngspice.process_measure(path)

        assert not output.empty
        assert list(output.columns) == ['v_th_l2h', 'v_th_h2l']
        assert len(output) == 20

def test_process_measure_with_mc_errors(measure_ngspice, get_file_path):
        path = get_file_path / "rawfiles" / "meas_mc_20_samples_2_columns_fails.raw"

        output = measure_ngspice.process_measure(path)

        assert not output.empty
        assert list(output.columns) == ['v_th_l2h', 'v_th_h2l']
        assert len(output) == 20