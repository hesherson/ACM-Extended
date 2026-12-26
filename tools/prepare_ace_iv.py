"""Expose the installed ACE IV artwork to HEMTT without shipping it in ACM.

Run python tools/prepare_ace_iv.py PATH/TO/ace_medical_treatment.pbo
after checkout and after updating ACE. ACE_MEDICAL_TREATMENT_PBO also works.
The PBO still supplies these resources in Arma. The local z/ tree is outside
addons/ and is excluded from version control and distribution.
"""
import argparse
from pathlib import Path
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = Path("z/ace/addons/medical_treatment")
FILES = ["IVBag.rvmat", "IVBag_nohq.paa"] + [
    f"IVBag_{fluid}_{volume}ml_ca.paa"
    for fluid in ("blood", "plasma", "saline") for volume in (250, 500, 1000)
]


def prepare(pbo):
    dest = ROOT / PREFIX / "data"
    listing = subprocess.check_output(["hemtt", "utils", "pbo", "inspect", str(pbo)])
    if b"prefix: z\\ace\\addons\\medical_treatment" not in listing.lower():
        raise ValueError("Expected the ACE medical_treatment addon")
    dest.mkdir(parents=True, exist_ok=True)
    if not dest.resolve().is_relative_to(ROOT):
        raise ValueError("Dependency directory points outside checkout")
    with tempfile.TemporaryDirectory(dir=dest) as directory:
        for name in FILES:
            extracted = Path(directory) / name.lower()
            subprocess.run(["hemtt", "utils", "pbo", "extract", str(pbo),
                            "data\\" + name, str(extracted)], check=True, stdout=subprocess.DEVNULL)
            if extracted.stat().st_size < 1024:
                raise ValueError(f"Incomplete ACE resource {name}")
        for resource in Path(directory).iterdir():
            os.replace(resource, dest / resource.name)
    print(f"Prepared {len(FILES)} ACE resources under {dest}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pbo", type=Path, nargs="?", default=os.getenv("ACE_MEDICAL_TREATMENT_PBO"))
    args = cli.parse_args()
    if not args.pbo:
        cli.error("Provide the path to ace_medical_treatment.pbo")
    prepare(args.pbo)
