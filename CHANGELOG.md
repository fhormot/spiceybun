# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog],
and this project adheres to [Semantic Versioning].

## [UNRELEASED]

### Fixed

- A simulation never waits for typed input
- `run` raises an error with the reason when an analysis is aborted or no results are written
- Results of an earlier run are deleted before a new run
- The first Monte Carlo run now follows the seed, so results for a given seed shift by one run
- Misspelled options raise a `TypeError` instead of being ignored
- `run` raises an error when a measurement needs an analysis that was not added
- Incomplete measurements and signals that are not text raise a clear error when added
- `run` checks the settings before it starts: analysis, signals, variables, Monte Carlo runs and library files
- `add_spiceinit` raises an error when the file does not exist
- A temperature, `mc_runs` or `seed` that is not a valid number raises a `ValueError`
- `add_ac` raises a `ValueError` on fewer than one point or a stop frequency below the start

## [0.4.0] - 2027-01-01

### Added

#### Ngspice class

- AC, DC, OP analysis
- `conditions` in the run output and in the `attrs` of each measurement DataFrame: corner, temperature and variables of the run
- Warning when a measurement has no value
- `minimum` and `maximum` limits on `measure.explicit`
- `get_report`: every measurement of the last run compared with its limits, one row per set of conditions

#### Xschem class

- Added
- Netlist directly from an Xschem schematic

### Changed

#### Ngspice class

- `set_variable` raises `ValueError` for a name the netlist does not have, instead of returning `None`
- `measure.explicit` raises `ValueError` for a name that is already used; both measurements got the last value, which could report a false pass
- An empty list as the value of a variable, temperature or library raises `ValueError` with its name, instead of `IndexError`

### Deprecated

### Removed

- `numpy` dependency, which was not used
- The bundled IHP SG13G2 models (`ng-libs`). Tests that need them use `PDK_ROOT`, and are skipped without it

#### Ngspice class

- Unused arguments: `**kwargs` of `Ngspice`

### Fixed

#### Ngspice class

- A failed simulation raises `RuntimeError` with the ngspice error and the conditions, instead of `CalledProcessError`
- Output folders and netlists with a space in their path
- Measurements from an earlier run are deleted before a new run
- A variable or library given as a list with one value
- A second `run()` no longer adds to the netlist of the first
- Variables keep the order they have in the netlist

#### Xschem class

- A missing schematic, missing symbol or failed export raises an error

### Security


## [0.3.1] - 2026-07-24

### Fixed

#### Ngspice class

- Bug where the Ngspice class didnt convert transient statement variables to float

## [0.3.0] - 2026-07-24

### Added

#### Ngspice class
- Set simulation temperature (or temperature sweep) using set_temperature() method

### Fixed
- Code documentation

#### Ngspice class
- Now checks if the DUT netlist path is valid or provided during initialization.
- Library can now be overwritten and swept (PVT).
- Variable/library/temperature setting now returns a dictionary. get_variables() method returns a list of dictionaries.

## [0.2.1] - 2026-07-04

### Fixed

- Reduced required python version from 3.14 to 3.12. The motivation for this is so the package can be used out-of-the-box in [IIC-OSIC-TOOLS](https://github.com/iic-jku/iic-osic-tools)

## [0.2.0] - 2026-07-04

- Initial release after v0.1.0 where the package is fully productive.

<!-- Links -->
[keep a changelog]: https://keepachangelog.com/en/1.0.0/
[semantic versioning]: https://semver.org/spec/v2.0.0.html

<!-- Versions -->
[unreleased]: https://github.com/fhormot/spiceybun/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/fhormot/spiceybun/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/fhormot/spiceybun/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/fhormot/spiceybun/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/fhormot/spiceybun/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/fhormot/spiceybun/releases/tag/v0.2.0