# SPICEYbun guide

The examples use this RC filter, saved as `filter.spice`. `{r}` is a variable that Python fills in.

```spice
V1 in 0 DC 0 AC 1 PULSE(0 1 0 1p 1p 1 2)
R1 in out {r}
C1 out 0 1n
```

## First simulation

```python
import pandas as pd

from spiceybun.ngspice import Ngspice

simulator = Ngspice("filter.spice")
simulator.set_output_path("results")
simulator.set_variable("r", "1k")

simulator.add_transient(5e-6)
simulator.save_signal("V(out)")

output = simulator.run()
waveform = pd.read_csv(output["result_path"], sep=r"\s+")
```

The other analyses are `add_op`, `add_dc` and `add_ac`. Use one analysis per run for now: with several, only the signals of the last one are saved.

`run` checks the settings before it starts ngspice. If ngspice fails or writes no results, it raises a `RuntimeError` with the reason.

## Sweeps and limits

Give a variable or the temperature a list, and `run` simulates every combination. This one runs six simulations.

```python
simulator = Ngspice("filter.spice")
simulator.set_output_path("results")
simulator.set_variable("r", ["1k", "2k"])
simulator.set_temperature([-40, 27, 125])

simulator.add_ac(1, 1e9, 10)
simulator.measure.explicit("meas ac gain FIND vm(out) AT=100k", minimum=0.7)

output = simulator.run()
report = simulator.get_report()
```

With more than one simulation, each value in `output` is a list with one item per simulation. `output["conditions"]` has the settings of each.

The report is a DataFrame with one row per measurement and set of conditions. Its `status` is `pass`, `fail` or `no limit`. A measurement without a value is a `fail`. Here the 2k rows fail.

## Corners

Give `add_library` a list of sections to simulate each corner. These names are from the IHP SG13G2 PDK.

```python
simulator.add_spiceinit("path/to/.spiceinit")
simulator.add_library("cornerMOSlv.lib", section=["mos_tt", "mos_ss", "mos_ff"])
```

ngspice looks up the library through the `sourcepath` in `.spiceinit`. The one from IHP needs `PDK_ROOT` and `PDK` set in your environment. With a full path to the library you don't need `add_spiceinit` for that. The path can't contain spaces.

## Monte Carlo

Use a library section with statistical models, then set the number of runs.

```python
simulator.add_library("cornerMOSlv.lib", section="mos_tt_stat")

output = simulator.run(mc=True, mc_runs=100, seed=1)
report = simulator.get_report()
```

The same seed gives the same results. The report has the lowest and highest value over all runs.

## Netlist from xschem

```python
from spiceybun.xschem import Xschem

netlist = Xschem("filter.sch").netlist()

simulator = Ngspice(netlist["path"])
```

The netlist is saved next to the schematic, unless you pass `path` or `name`.
