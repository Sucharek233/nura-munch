#!/usr/bin/env python3
"""Check that every PMIC regulator voltage in the munch dts can be set.

A regulator only moves in fixed steps. If no step lies between min and max,
the driver refuses that regulator, and with it all the others of its PMIC:
no storage, no display, no boot.

usage: check-regulators.py [file.dts]
"""
import pathlib
import re
import sys

# (lowest uV, highest selector, step uV), from qcom-rpmh-regulator.c and
# qcom-pm8008-regulator.c in the kernel
NLDO = (320000, 123, 8000)
PLDO = (1504000, 255, 8000)
PLDO_LV = (1504000, 62, 8000)
HFSMPS = (320000, 215, 8000)
FTSMPS = (300000, 263, 4000)
BOB = (3000000, 31, 32000)
P_NLDO = (528000, 122, 8000)
P_PLDO = (1504000, 237, 8000)


def table(kinds):
    return {f"{prefix}{n}": rng for prefix, rng, numbers in kinds for n in numbers}


PM8150 = table([
    ("smps", FTSMPS, (1, 2, 3, 6, 7, 8, 9, 10)), ("smps", HFSMPS, (4, 5)),
    ("ldo", NLDO, (1, 3, 4, 5, 6, 8, 9, 11, 18)),
    ("ldo", PLDO, (2, 7, 10, 13, 16, 17)), ("ldo", PLDO_LV, (12, 14, 15))])
PM8150L = table([
    ("smps", FTSMPS, range(1, 8)), ("smps", HFSMPS, (8,)),
    ("ldo", PLDO_LV, (1, 8)), ("ldo", NLDO, (2, 3)),
    ("ldo", PLDO, (4, 5, 6, 7, 9, 10, 11))]) | {"bob": BOB}
PM8008 = table([("ldo", P_NLDO, (1, 2)), ("ldo", P_PLDO, range(3, 8))])
PMICS = {"qcom,pm8150-rpmh-regulators": PM8150,
         "qcom,pm8150l-rpmh-regulators": PM8150L,
         "qcom,pm8008": PM8008}


def main():
    here = pathlib.Path(__file__).resolve().parent.parent
    path = sys.argv[1] if len(sys.argv) > 1 else (
        here / "device/linux-postmarketos-qcom-sm8250-munch/sm8250-xiaomi-munch.dts")
    text = pathlib.Path(path).read_text(encoding="utf-8")
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)

    stack, checked, bad, seen = [], 0, 0, set()
    for token in re.findall(r"[^{};]*[{;]|\}", text):
        token = token.strip()
        if token.endswith("{"):
            stack.append({"name": token[:-1].split(":")[-1].strip()})
        elif token == "}":
            if not stack:
                continue
            node = stack.pop()
            pmic = next((n["pmic"] for n in reversed(stack) if "pmic" in n), None)
            if pmic is None or "min" not in node:
                continue
            seen.add(pmic)
            low, last, step = PMICS[pmic][node["name"]]
            first = max(0, -(-(node["min"] - low) // step))
            checked += 1
            if first > last or low + first * step > node["max"]:
                bad += 1
                print(f"{pmic} {node['name']}: no step between {node['min']} "
                      f"and {node['max']} uV (steps of {step} from {low})")
        elif stack:
            m = re.match(r'compatible = "([^"]+)"', token)
            if m and m[1] in PMICS:
                stack[-1]["pmic"] = m[1]
            m = re.match(r"regulator-(min|max)-microvolt = <(\d+)>", token)
            if m:
                stack[-1][m[1]] = int(m[2])

    missing = set(PMICS) - seen
    if missing:
        print("not found in the dts:", ", ".join(sorted(missing)))
    print(f"{checked} regulators checked, {bad} bad")
    return 1 if bad or missing else 0


if __name__ == "__main__":
    sys.exit(main())
