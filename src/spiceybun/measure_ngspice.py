import pandas as pd

class Measure_ngspice():
        def __init__(self):
                self._measure = []

                self._results = pd.DataFrame()

        def get_measurements(self) -> list:
                """
                Get the measurements that were added.

                Returns:
                        list: One dictionary per measurement, with its `name`, `analysis`, `measure`, `minimum` and `maximum`.
                """
                return self._measure
        
        def get_results(self) -> pd.DataFrame:
                """
                Get the results read last.

                Returns:
                        DataFrame: As returned by `process_measure`. Empty before the first read.
                """
                return self._results
        
        def explicit(self, measure: str, minimum: float | None = None, maximum: float | None = None) -> str:
                """
                Add a SPICE measurement, with the limits its value must stay within.

                Args:
                        measure (str): Full statement, such as `meas tran v_max MAX V(v_out)`.
                        minimum (float, optional): Lowest value that passes.
                        maximum (float, optional): Highest value that passes.

                Returns:
                        str: The measurement statement.

                Raises:
                        ValueError: If a limit is not a number, the minimum is above the maximum, or the name is already used.
                """
                arguments = measure.split()
                minimum, maximum = (None if limit is None else float(limit) for limit in (minimum, maximum))

                if minimum is not None and maximum is not None and minimum > maximum:
                        raise ValueError(f"Spiceybun: minimum {minimum} is above maximum {maximum} for {arguments[2]}.")

                if arguments[2].lower() in (known['name'].lower() for known in self._measure):
                        raise ValueError(f"Spiceybun: measurement {arguments[2]} already exists.")

                self._measure.append({
                        "name": arguments[2],
                        "analysis": arguments[1],
                        "measure": measure,
                        "minimum": minimum,
                        "maximum": maximum
                        })

                return measure

        def process_measure(self, path) -> pd.DataFrame:
                """
                Read a measurement file written by ngspice.

                Args:
                        path (str | Path): Path of the measurement file.

                Returns:
                        DataFrame: One column per measurement and one row per Monte Carlo run.
                """
                self._results = pd.read_csv(path, delimiter=' ', header=0)

                return self.get_results()