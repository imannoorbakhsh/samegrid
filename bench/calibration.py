"""Run the calibration with the old or the new compare(). Other arguments are passed on."""
import sys

from measure import VERSIONS

from samegrid import calibrate

if __name__ == "__main__":
    calibrate.compare = VERSIONS[sys.argv.pop(1)]  # type: ignore[assignment]
    calibrate.main()
