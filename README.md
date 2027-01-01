# SPICEYbun

Analog circuit verification with ngspice and Python.

# Install

```sh
# With uv
uv add spiceybun

# With pip
pip install spiceybun
```

You need:

- Python 3.12 or newer
- [ngspice](https://ngspice.sourceforge.io) on your `PATH`
- [xschem](https://xschem.sourceforge.io) on your `PATH` (only for netlists from schematics)

# Usage

```python
from spiceybun.ngspice import Ngspice

simulator = Ngspice("netlist.spice")
simulator.set_output_path("results")

simulator.add_transient(500e-9)
simulator.save_signal("V(v_out)")

output = simulator.run()

# File with the saved signals
print(output["result_path"])
```

- The [guide](https://github.com/fhormot/spiceybun/blob/main/docs/guide.md) shows sweeps, limits, corners, Monte Carlo and netlists from xschem.
- The [minimum example](https://github.com/fhormot/spiceybun/blob/main/examples/01_minimum_example/main.py) is a complete script with its netlist and two measurements.

# Long term roadmap

Still missing:

- **Analyses**
    - DISTO
    - NOISE
    - PZ
    - SENS
    - SP
    - TF
    - Transient noise
    - PSS
- **Variables and libraries**
    - Equations
    - Advanced variable features (distribution, limits, etc.)
    - Library correlation
- **Simulator**
    - Simulator options
    - Parameter alteration
