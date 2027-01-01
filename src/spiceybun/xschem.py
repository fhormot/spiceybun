import subprocess
from pathlib import Path


class Xschem:
    def __init__(self, path: str | Path):
        """
        Set the schematic to netlist.

        Args:
            path (str | Path): Path of the schematic file.
        """
        self.path = path

    def netlist(
        self, *, path: str | Path | None = None, name: str | None = None
    ) -> dict:
        """
        Generate the netlist for the Xschem schematic.

        Args:
            path (str | Path, optional): Output folder. Defaults to the folder of the schematic.
            name (str, optional): File name of the netlist. Defaults to the schematic name with `.spice`.

        Returns:
            dict: `stdout` and `stderr` of xschem, and the `path` of the netlist.

        Raises:
            FileNotFoundError: If the schematic does not exist.
            RuntimeError: If a symbol is missing or xschem writes no netlist.
        """

        input_path = self.path
        output_path = Path(input_path).parent if path is None else path
        name = Path(input_path).with_suffix(".spice").name if name is None else name

        if not Path(input_path).is_file():
            raise FileNotFoundError(f"Spiceybun: Schematic not found: {input_path}")

        netlist_path = Path(output_path, name)
        netlist_path.parent.mkdir(parents=True, exist_ok=True)
        netlist_path.unlink(missing_ok=True)

        command = [
            "xschem",
            "--netlist",
            "--spice",
            "-x",
            "--quit",
            "-o",
            str(output_path),
            "-N",
            str(name),
            str(input_path),
        ]
        output = subprocess.run(command, capture_output=True, text=True, check=False)

        netlist = netlist_path.read_text() if netlist_path.exists() else ""
        missing = [
            line.strip("* !") for line in netlist.splitlines() if "IS MISSING" in line
        ]

        if missing:
            raise RuntimeError(
                f"Spiceybun: Symbols missing in {input_path}:\n" + "\n".join(missing)
            )

        if output.returncode != 0 or not netlist:
            raise RuntimeError(
                f"Spiceybun: xschem failed with code {output.returncode} on {input_path}.\n{output.stdout}{output.stderr}"
            )

        return {
            "stdout": output.stdout,
            "stderr": output.stderr,
            "path": str(netlist_path),
        }
