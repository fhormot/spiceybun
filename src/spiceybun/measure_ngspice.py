import pandas as pd

class Measure_ngspice():
        def __init__(self):
                self._measure = []

                self._results = pd.DataFrame()

        def get_measurements(self) -> list:
                return self._measure
        
        def get_results(self) -> object:
                return self._results
        
        def explicit(self, measure: str, minimum: float | None = None, maximum: float | None = None) -> str:
                """
                Add a SPICE measurement, with the limits its value must stay within.

                Returns:
                        str: The measurement statement.

                Raises:
                        ValueError: If a limit is not a number, or the minimum is above the maximum.
                """
                arguments = measure.split()
                minimum, maximum = (None if limit is None else float(limit) for limit in (minimum, maximum))

                if minimum is not None and maximum is not None and minimum > maximum:
                        raise ValueError(f"Spiceybun: minimum {minimum} is above maximum {maximum} for {arguments[2]}.")

                self._measure.append({
                        "name": arguments[2],
                        "analysis": arguments[1],
                        "measure": measure,
                        "minimum": minimum,
                        "maximum": maximum
                        })

                return measure

        def process_measure(self, path) -> object:
                self._results = pd.read_csv(path, delimiter=' ', header=0)

                return self.get_results()