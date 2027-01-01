# SPICEybun

An NGSPICE wrapper for simplified verification.

# Usage

```Python
from spiceybun.ngspice import Ngspice

# Simulator setup
simulator = Ngspice(path_netlist)
simulator.set_output_path(path_output)

simulator.add_transient(500e-9, t_step=10e-12)

simulator.save_signal('V(v_out)')

output = simulator.run()

```

## Limits

Give a measurement a `minimum`, a `maximum` or both. `get_report` compares every run with them.

```Python
simulator.measure.explicit(
    'meas tran t_rise TRIG v(v_in) VAL=0.75 RISE=1 TARG v(v_out) VAL=0.75 RISE=1',
    maximum=500e-12
)

simulator.run()

report = simulator.get_report()
```

The report is a DataFrame with one row per measurement and set of conditions. Its `status` is `pass`, `fail` or `no limit`. A measurement without a value is a `fail`.

# Documentation
TBD

# Long term roadmap

- [ ] Enabling basic functionality:
    - [ ] All analysis statements
        - [x] Transient
        - [x] OP, DC
        - [x] AC
        - [ ] DISTO
        - [ ] NOISE
        - [ ] PZ
        - [ ] SENS
        - [ ] SP
        - [ ] TF
        - [ ] Transient noise
        - [ ] PSS
    - [ ] Libraries
        - [x] Library inclusion
        - [x] Library sweep
        - [ ] Library correlation
    - [ ] Variables
        - [x] Simple variables
        - [ ] Equations
        - [ ] Advanced variable features (distribution, limits, etc.)
    - [ ] Measurements
        - [x] Explicit spice input
- [x] Sweeps
- [x] Monte Carlo
- [ ] Advanced features
    - [x] Netlist from XSchem
    - [ ] Simulator options
    - [ ] Report generation
    - [ ] Simulator error handling
    - [ ] Parameter alteration