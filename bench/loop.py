"""Call one version of compare() several times. This is the program that flame.sh profiles."""
import sys

from measure import VERSIONS
from workload import CASES, make_call

if __name__ == "__main__":
    version, case, calls = sys.argv[1], sys.argv[2], int(sys.argv[3])
    args, kw = make_call(**CASES[case])
    for _ in range(calls):
        VERSIONS[version](*args, **kw)
