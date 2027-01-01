import re
import shlex
import subprocess
import warnings
from itertools import product
from math import isfinite
from pathlib import Path

import pandas as pd

from spiceybun.measure_ngspice import Measure_ngspice
from spiceybun.variable import Variable


class Ngspice:
    def __init__(self, path_netlist):
        """
        Read the netlist at `path_netlist` and find its `{variable}` placeholders.

        Args:
                path_netlist (str | Path): Path of the netlist file.

        Raises:
                ValueError: If the path is empty.
                FileNotFoundError: If the netlist does not exist.
        """
        self._netlist = []
        self._analysis = []
        self._variables = []
        self._libraries = []
        self._plots = []
        self._spiceinit = ""
        self._plot_all = False
        self._path_netlist = path_netlist
        self._output_path = Path(__file__).parent
        self.measure = Measure_ngspice()
        self._results = {}

        self._read_dut_nelist()

    def _read_dut_variables(self) -> None:
        """
        Add a variable for each `{name}` in the netlist, in order of appearance.
        """
        known = {variable.get_name() for variable in self._variables}
        names = dict.fromkeys(re.findall(r"\{(\w+)\}", "".join(self._netlist_dut)))

        self._variables.extend(Variable(name) for name in names if name not in known)

    def _read_dut_nelist(self) -> None:
        """
        Read the netlist file and its variables.

        Raises:
                ValueError: If the netlist path is empty.
                FileNotFoundError: If the netlist file does not exist.
        """
        if not self._path_netlist:
            raise ValueError("Spiceybun: Netlist path cannot be empty.")

        if not Path(self._path_netlist).is_file():
            raise FileNotFoundError(
                f"Spiceybun: The file '{self._path_netlist}' does not exist."
            )

        with open(self._path_netlist, "r") as f:
            self._netlist_dut = f.readlines()

        self._read_dut_variables()

    def _run_folder(self, **kwargs) -> Path:
        """
        Get the output folder of a run: the output path, or its subfolder `id` in a sweep.
        """
        return Path(self._output_path, kwargs.get("id", ""))

    def _include(self, path) -> str:
        """
        Add an include statement to the netlist and return it.
        """
        statement = f'.include "{path}"'
        self._netlist.append(statement)

        return statement

    def _write_netlist_dut(self, **kwargs) -> str:
        """
        Write the DUT netlist to the run folder and return its path.
        """
        path = self._run_folder(**kwargs) / "netlist.spice"
        path.write_text("".join(self._netlist_dut))

        return str(path)

    def _write_netlist(self, **kwargs) -> str:
        """
        Write the complete testbench netlist to the run folder and return its path.
        """
        self._add_control(**kwargs)
        self._netlist.append(".end")

        path = self._run_folder(**kwargs) / "tb_test.spice"
        path.write_text("\n".join(self._netlist))
        self._netlist_output = str(path)

        return self._netlist_output

    def _write_run_command(self, **kwargs) -> str:
        """
        Write a script that runs the simulation and can be rerun by hand, and return its path.
        """
        folder = self._run_folder(**kwargs)
        log = shlex.quote(str(folder / "output.log"))
        netlist = shlex.quote(self._netlist_output)

        path = folder / "run_command"
        path.write_text(f"#!/bin/bash\nngspice -b -o {log} {netlist} -a < /dev/null")
        path.chmod(0o755)

        return str(path)

    def _write_spiceinit(self, **kwargs) -> str:
        """
        Copy the .spiceinit file, if one is set, to the run folder and return its path.
        """
        if self._spiceinit == "":
            return ""

        path = self._run_folder(**kwargs) / ".spiceinit"
        path.write_text(Path(self._spiceinit).read_text())

        return str(path)

    def _add_control(self, **kwargs) -> list:
        """
        Add parameters, analyses, saved signals and measurements to the netlist.

        Args:
                variables (list, optional): Variables and libraries of this run. Default is all of them.
                mc (bool, optional): Repeat the analyses as a Monte Carlo loop. Default is False.
                mc_runs (int, optional): Number of Monte Carlo runs. Default is 350.
                seed (int, optional): Monte Carlo seed. Default is 1.

        Returns:
                list: The statements added to the netlist.
        """
        mc = kwargs.get("mc", False)
        variables = kwargs.get("variables", self._libraries + self._variables)

        statements = ["\n* Control statements added by spicybun"]
        statements.extend(variable.get_value_definition() for variable in variables)
        statements.append("\n.control")
        statements.extend(self._netlist_define_measurement_setup(**kwargs))

        if mc:
            statements.extend(
                [
                    "\n\t* Monte Carlo analysis",
                    f"\tsetseed {kwargs.get('seed', 1)}",
                    "\treset",
                    f"\tlet mc_runs={kwargs.get('mc_runs', 350)}",
                    "\tlet mc_index=0",
                    "\n\twhile mc_index < mc_runs",
                ]
            )

        for element in self._analysis:
            statements.extend(
                [f"\t\t{element}", "\t\tif $sim_status", "\t\t\tquit 1", "\t\tend"]
            )

        statements.extend(self._netlist_define_plot(**kwargs))
        statements.extend(self._netlist_define_measurement_write(**kwargs))

        if mc:
            statements.extend(
                [
                    "\n\t\tlet mc_index = mc_index + 1",
                    "\t\treset",
                    "\n\t* End of Monte Carlo iteration",
                    "\tend",
                ]
            )

        statements.extend(["\n\texit", ".endc\n"])

        self._netlist.extend(statements)
        return statements

    def _netlist_define_plot(self, **kwargs) -> list:
        """
        Get the statements that write the saved signals to `output.raw`.
        """
        path = self._run_folder(**kwargs) / "output.raw"
        statements = ["\n\t\tset wr_vecnames", "\t\tset wr_singlescale"]

        if self._plot_all:
            statements.extend(["\t\tsave all", f"\t\twrdata '{path}' all"])
        else:
            statements.append(f"\t\twrdata '{path}' {' '.join(self._plots)}")

        return statements

    def _netlist_define_measurement_setup(self, **kwargs) -> list:
        """
        Get the statements that start the measurement file with a header of names.
        """
        measurements = self.measure.get_measurements()

        if not measurements:
            return []

        path = self._run_folder(**kwargs) / "results" / "measurements.raw"
        names = " ".join(measure["name"] for measure in measurements)

        return [
            "\t*Prepare measurement output file with a header",
            f'\techo "{names}" > "{path}"',
        ]

    def _netlist_define_measurement_write(self, **kwargs) -> list:
        """
        Get the statements that run the measurements and append their values to the measurement file.
        """
        measurements = self.measure.get_measurements()
        statements = ["\n\t\t* Measurements"]
        statements.extend(f"\t\t{measure['measure']}" for measure in measurements)

        if measurements:
            path = self._run_folder(**kwargs) / "results" / "measurements.raw"
            values = " ".join(f"$&{measure['name']}" for measure in measurements)
            statements.append("\n\t\t* Measurement output in separate files")
            statements.append(f'\t\techo "{values}" >> "{path}"')

        return statements

    def _run_single_run(self, **kwargs) -> dict:
        """
        Run one simulation.

        Args:
                id (str, optional): Subfolder of this run in a sweep. Defaults to the output folder itself.
                variables (list, optional): Variables to use. Defaults to all of them.
                mc (bool, optional): Whether to run a Monte Carlo simulation.
                mc_runs (int, optional): Number of Monte Carlo runs.
                seed (int, optional): Seed of the random draws.

        Returns:
                dict: stdout, stderr, returncode, result_path, measurement_path and conditions.

        Raises:
                RuntimeError: If ngspice fails, an analysis is aborted, or results or measurements are missing.
        """
        self._netlist = []

        folder = self._run_folder(**kwargs)
        log_path = folder / "output.log"
        result_path = folder / "output.raw"
        measurement_path = folder / "results" / "measurements.raw"

        measurement_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.unlink(missing_ok=True)
        result_path.unlink(missing_ok=True)
        measurement_path.unlink(missing_ok=True)

        self._include(self._write_netlist_dut(**kwargs))
        self._write_spiceinit(**kwargs)
        self._write_netlist(**kwargs)
        command_path = self._write_run_command(**kwargs)

        variables = kwargs.get("variables", self._libraries + self._variables)
        conditions = {
            variable.get_name(): variable.get_value() for variable in variables
        }

        output = subprocess.run(
            ["bash", command_path], capture_output=True, text=True, check=False
        )

        if output.returncode != 0:
            raise RuntimeError(
                f"Spiceybun: ngspice failed with code {output.returncode} at {conditions}.\n{self._failure_reason(log_path, output.stderr)}\nFull log: {log_path}"
            )

        if self.measure.get_measurements() and not measurement_path.exists():
            raise RuntimeError(
                f"Spiceybun: ngspice wrote no measurements at {conditions}. Full log: {log_path}"
            )

        if (
            self._plot_all or self._plots or not self.measure.get_measurements()
        ) and not result_path.exists():
            raise RuntimeError(
                f"Spiceybun: ngspice wrote no results at {conditions}.\n{self._failure_reason(log_path, output.stderr)}\nFull log: {log_path}"
            )

        (folder / "run.log").write_text(output.stdout)

        return {
            "stdout": output.stdout,
            "stderr": output.stderr,
            "returncode": output.returncode,
            "result_path": str(result_path),
            "measurement_path": str(measurement_path),
            "conditions": conditions,
        }

    def _failure_reason(self, log_path: Path, stderr: str) -> str:
        """
        Get the error lines of a failed simulation from its log, with the circuit line they point to, or the end of the log if none are marked as errors.
        """
        log = log_path.read_text(errors="replace") if log_path.exists() else ""
        lines = [line for line in (log + "\n" + stderr).splitlines() if line.strip()]
        marked = [
            bool(
                re.search(
                    r"error|fatal|could not find|unknown|no such|aborted|singular",
                    line,
                    re.IGNORECASE,
                )
            )
            for line in lines
        ]
        errors = [
            line
            for idx, line in enumerate(lines)
            if marked[idx] or (idx and marked[idx - 1] and lines[idx - 1].endswith(":"))
        ]

        return "\n".join(errors[:10] or lines[-10:])

    def _run_sweep(self, sweep_list, **kwargs) -> dict:
        """
        Run one simulation per combination of variables, each in its own numbered subfolder.

        Args:
                sweep_list (list): One list of variables per run.
                **kwargs: Passed on to each run.

        Returns:
                dict: The keys of a single run, each with a list of values, one per run.
        """
        results = [
            self._run_single_run(variables=run, id=f"{idx}", **kwargs)
            for idx, run in enumerate(sweep_list)
        ]

        return {key: [result[key] for result in results] for key in results[0]}

    def _set_or_add(self, variables: list, name: str, type: str, value) -> dict:
        """
        Set the value of the named variable in the list, adding it if it is not there.
        """
        variable = next((v for v in variables if v.get_name() == name), None)

        if variable is None:
            variable = Variable(name=name, type=type)
            variables.append(variable)

        variable.set_value(value)

        return variable.get_dict()

    def _set_analysis(self, statement: str) -> str:
        """
        Add an analysis statement, replacing an earlier one of the same kind.
        """
        kind = statement.split()[0]
        self._analysis = [x for x in self._analysis if not x.startswith(kind)]
        self._analysis.append(statement)

        return statement

    def get_variables(self) -> list:
        """
        Get the name and value of each variable in the netlist.

        Returns:
                list: One dictionary per variable, with its `name` and `value`. Includes the temperature once it is set.
        """
        return [variable.get_dict() for variable in self._variables]

    def get_sim_output(self) -> dict:
        """
        Get the output of the last run, as returned by `run`.

        Returns:
                dict: The output of the last run. Empty before the first run.
        """
        return self._results

    def get_measurements(self) -> list:
        """
        Get the measurements of the last run.

        Returns:
                list: One pandas DataFrame per run, with the conditions of the run in `attrs`. Empty if nothing was measured.

        Warns:
                UserWarning: If a measurement has no value in one or more runs.
        """
        output = self.get_sim_output()

        if "measurement_path" not in output:
            return []

        locations, conditions = output["measurement_path"], output["conditions"]

        if not isinstance(locations, list):
            locations, conditions = [locations], [conditions]

        results = []

        for location, condition in zip(locations, conditions):
            if not Path(location).exists():
                continue

            measurement = self.measure.process_measure(location)
            measurement.attrs = dict(condition)
            results.append(measurement)

            for name, failed in measurement.isna().sum().items():
                if failed:
                    warnings.warn(
                        f"Spiceybun: {name} has no value in {failed} of {len(measurement)} runs at {condition}.",
                        stacklevel=2,
                    )

        return results

    def get_report(self) -> pd.DataFrame:
        """
        Compare the measurements of the last run with their limits.

        Returns:
                pd.DataFrame: One row per measurement and set of conditions, with the lowest and highest value, the limits and a status: `pass`, `fail` or `no limit`. A measurement with a missing value is a `fail`.

        Raises:
                RuntimeError: If a run has no measurement results.
        """
        conditions = self.get_sim_output().get("conditions", [])
        expected = len(conditions) if isinstance(conditions, list) else 1
        measurements = self.get_measurements()

        if not measurements or len(measurements) != expected:
            raise RuntimeError(
                f"Spiceybun: {len(measurements)} of {expected} runs have measurement results."
            )

        rows = []

        for results in measurements:
            for measure in self.measure.get_measurements():
                values = results[measure["name"]]
                lowest, highest = values.min(), values.max()
                minimum, maximum = measure["minimum"], measure["maximum"]

                if values.empty or values.isna().any():
                    status = "fail"
                elif minimum is None and maximum is None:
                    status = "no limit"
                else:
                    within = (minimum is None or lowest >= minimum) and (
                        maximum is None or highest <= maximum
                    )
                    status = "pass" if within else "fail"

                rows.append(
                    {
                        **results.attrs,
                        "measurement": measure["name"],
                        "lowest": lowest,
                        "highest": highest,
                        "minimum": minimum,
                        "maximum": maximum,
                        "status": status,
                    }
                )

        return pd.DataFrame(rows)

    def set_variable(self, name: str, value: float | str | list) -> dict:
        """
        Set the value of a netlist variable. A list runs one simulation per value.

        Args:
                name (str): Name of the variable, as written in the netlist without the braces.
                value (float | str | list): Value, or list of values to sweep.

        Returns:
                dict: The name and value of the variable.

        Raises:
                ValueError: If the netlist has no variable with this name.
                ValueError: If the list is empty.
        """
        for variable in self._variables:
            if variable.get_name() == name:
                variable.set_value(value)
                return variable.get_dict()

        known = (
            ", ".join(sorted(variable.get_name() for variable in self._variables))
            or "none"
        )
        raise ValueError(
            f"Spiceybun: No variable '{name}' in {self._path_netlist}. Known variables: {known}."
        )

    def set_temperature(self, temperature: float | str | list) -> dict:
        """
        Set the simulation temperature in °C. A list runs one simulation per value.

        Args:
                temperature (float | str | list): Temperature in °C, or list of temperatures to sweep.

        Returns:
                dict: The name and value of the temperature variable.

        Raises:
                ValueError: If the list is empty, or a temperature is not a number.
        """
        values = temperature if isinstance(temperature, list) else [temperature]

        for value in values:
            try:
                valid = isfinite(float(value))
            except (TypeError, ValueError):
                valid = False

            if not valid:
                raise ValueError(
                    f"Spiceybun: temperature must be a number, not {value!r}."
                )

        return self._set_or_add(
            self._variables, "temperature", "temperature", temperature
        )

    def add_library(self, library_path: str, section: str | list = "") -> dict:
        """
        Add a library, or change the section of one already added. A list of sections runs one simulation per section.

        Args:
                library_path (str): Path of the library file. ngspice does not accept spaces in it.
                section (str | list, optional): Section to use, or list of sections to sweep.

        Returns:
                dict: The path and section of the library, as name and value.

        Raises:
                ValueError: If the list is empty.
        """
        return self._set_or_add(self._libraries, library_path, "library", section)

    def add_transient(
        self,
        t_stop: float | str,
        *,
        t_step: float | str | None = None,
        t_start: float | str = 0,
        t_max: float | str | None = None,
    ) -> str:
        """
        Add a transient analysis, replacing an earlier one.

        Args:
                t_stop (float): Stop time.
                t_step (float, optional): Time step. Default is (t_stop - t_start) / 50.
                t_start (float, optional): Start time. Default is 0.
                t_max (float, optional): Largest time step. Default is 10 times t_step.

        Returns:
                str: The analysis statement.
        """
        t_stop = float(t_stop)
        t_start = float(t_start)
        t_step = (t_stop - t_start) / 50 if t_step is None else float(t_step)
        t_max = t_step * 10 if t_max is None else float(t_max)

        return self._set_analysis(f"tran {t_step} {t_stop} {t_start} {t_max}")

    def add_ac(
        self, f_start: float | str, f_stop: float | str, n: int, *, type: str = "dec"
    ) -> str:
        """
        Add an AC analysis, replacing an earlier one.

        Args:
                f_start (float): Start frequency.
                f_stop (float): Stop frequency.
                n (int): Number of points: per decade, per octave, or in total for a linear sweep.
                type (str, optional): 'dec', 'oct' or 'lin'. Default is 'dec'.

        Returns:
                str: The analysis statement.

        Raises:
                ValueError: If `n` is not a whole number of at least 1, or the frequencies are negative, infinite or in the wrong order.
        """
        if float(n) < 1 or not float(n).is_integer():
            raise ValueError(
                f"Spiceybun: n must be a whole number of at least 1, not {n!r}."
            )

        if not 0 <= float(f_start) <= float(f_stop) < float("inf"):
            raise ValueError(
                f"Spiceybun: f_start ({f_start}) must be at least 0 and not above f_stop ({f_stop})."
            )

        return self._set_analysis(
            f"ac {type} {int(n)} {float(f_start)} {float(f_stop)}"
        )

    def add_op(self) -> str:
        """
        Add an operating point analysis.

        Returns:
                str: The analysis statement.
        """
        return self._set_analysis("op")

    def add_dc(
        self, source: str, start: float | str, stop: float | str, step: float | str
    ) -> str:
        """
        Add a DC sweep, replacing an earlier one.

        Args:
                source (str): What to sweep: a voltage or current source, a resistor, or the temperature.
                start (float): Start value.
                stop (float): Stop value.
                step (float): Step size.

        Returns:
                str: The analysis statement.
        """
        return self._set_analysis(
            f"dc {source} {float(start)} {float(stop)} {float(step)}"
        )

    def add_spiceinit(self, spiceinit_path) -> str:
        """
        Set the .spiceinit file to use. It is copied to the folder of each run.

        Args:
                spiceinit_path (str | Path): Path of the .spiceinit file.

        Returns:
                str | Path: The path as given.

        Raises:
                FileNotFoundError: If the file does not exist.
        """
        if spiceinit_path != "" and not Path(spiceinit_path).is_file():
            raise FileNotFoundError(f"Spiceybun: File not found: {spiceinit_path}")

        self._spiceinit = spiceinit_path

        return self._spiceinit

    def save_signal(self, signal: str | list) -> list:
        """
        Add one signal or a list of signals to save.

        Args:
                signal (str | list): Signal such as `V(v_out)`, or list of signals.

        Returns:
                list: All signals to save, including those added earlier.

        Raises:
                TypeError: If the signal is not a string or a list of strings.
        """
        signals = signal if isinstance(signal, list) else [signal]

        if not all(isinstance(item, str) for item in signals):
            raise TypeError("Spiceybun: Signal must be a string or a list of strings.")

        self._plots.extend(signals)

        return self._plots

    def save_signal_all(self, flag) -> bool:
        """
        Choose whether to save all signals instead of only the listed ones.

        Args:
                flag (bool): True to save all signals.

        Returns:
                bool: The flag as given.
        """
        self._plot_all = flag

        return self._plot_all

    def set_output_path(self, output_path) -> None:
        """
        Set the folder for the simulation results.

        Args:
                output_path (str | Path): Path of the folder.
        """
        self._output_path = output_path

    def _check(self, mc_runs: int, seed: int) -> None:
        """
        Check the settings before anything is written or simulated.
        """
        if not self._analysis:
            raise ValueError("Spiceybun: no analysis added.")

        if not (self._plots or self._plot_all or self.measure.get_measurements()):
            raise ValueError("Spiceybun: no signal or measurement to save.")

        empty = [
            variable.get_name()
            for variable in self._variables
            if any(split.get_value() == "" for split in variable.get_split())
        ]

        if empty:
            raise ValueError(f"Spiceybun: no value set for {', '.join(empty)}.")

        for name, value in {"mc_runs": mc_runs, "seed": seed}.items():
            if not isinstance(value, int) or value < 1:
                raise ValueError(
                    f"Spiceybun: {name} must be a whole number of at least 1, not {value!r}."
                )

        for library in self._libraries:
            path = Path(library.get_name())

            if path.is_absolute() and not path.is_file():
                raise FileNotFoundError(f"Spiceybun: Library not found: {path}")

        kinds = [statement.split()[0] for statement in self._analysis]

        for measurement in self.measure.get_measurements():
            if measurement["analysis"].lower() not in kinds:
                raise ValueError(
                    f"Spiceybun: measurement {measurement['name']} needs a {measurement['analysis']} analysis, which was not added."
                )

    def run(self, *, mc: bool = False, mc_runs: int = 350, seed: int = 1) -> dict:
        """
        Run the simulation, once per combination of the values given as lists.

        Args:
                mc (bool, optional): Run a Monte Carlo analysis. Default is False.
                mc_runs (int, optional): Number of Monte Carlo runs. Default is 350.
                seed (int, optional): Monte Carlo seed. Default is 1.

        Returns:
                dict: stdout, stderr, returncode, result_path, measurement_path and conditions. With more than one combination, each is a list with one value per run.

        Raises:
                ValueError: If there is no analysis, nothing to save, a variable without a value, `mc_runs` or `seed` is not a whole number of at least 1, or a measurement needs an analysis that was not added.
                FileNotFoundError: If a library given with its full path does not exist.
                RuntimeError: If ngspice fails or writes no results.
        """
        self._check(mc_runs, seed)

        options = {"mc": mc, "mc_runs": mc_runs, "seed": seed}
        combinations = list(
            product(
                *(
                    variable.get_split()
                    for variable in self._libraries + self._variables
                )
            )
        )

        if len(combinations) == 1:
            self._results = self._run_single_run(variables=combinations[0], **options)
        else:
            self._results = self._run_sweep(combinations, **options)

        return self.get_sim_output()
