"""
Convert the per-split CSVs published in data.tar.gz into the single-file form the
benchmark scripts expect.

For each directory given on the command line, this concatenates test.csv, train.csv,
and val.csv into data.csv and writes splits.json recording the index range each split
occupies. Both outputs are written *into that same directory*. The benchmark scripts
then consume them as:

    --data-path   ../data/<dataset>/data.csv
    --splits-file ../data/<dataset>/splits.json

Concatenation order is test, train, val -- in that order. This is not arbitrary: the
ranges in splits.json index into data.csv, so rebuilding data.csv in any other order
(train first, say) gives the same partition but different indices and a different
file. That mismatch still trains and still yields plausible numbers, so it fails
silently. For HIV the correct result is:

    [{"test": "0-4112", "train": "4113-37013", "val": "37014-41126"}]

Details that matter for byte-for-byte comparison: the header is taken from test.csv,
data.csv is written with CRLF line endings (csv.writer's default), and splits.json
has no trailing newline.

Usage -- name the dataset directories explicitly:

    cd data
    python3 v2ify_data.py barriers_cycloadd barriers_e2 barriers_rdb7 barriers_rgd1 \
        barriers_sn2 hiv logP multi_molecule pcba_random pcba_random_nans \
        pcba_scaffold pcqm4mv2 qm9

Do not use `python3 v2ify_data.py data/*`. That glob also matches this script itself
and timing/, neither of which contains test.csv; the run converts datasets in glob
order and then dies with FileNotFoundError partway through, leaving some converted and
some not. To process everything automatically, skip directories that
lack the inputs:

    for d in */; do [ -f "$d/test.csv" ] && python3 v2ify_data.py "${d%/}"; done

Some datasets in data.tar.gz also ship *_constraints.csv files (atom_bond_137k,
bde_charges, charges_eps_4, charges_eps_78). This script ignores them, and no
constraint-based benchmark is reported in the chemprop v2 paper, so nothing published
depends on converting them.
"""

import sys
import csv
import json

data_paths = sys.argv[1:]

for data_path in data_paths:
    test_end = None
    train_end = None
    val_end = None

    with (
        open(data_path + "/test.csv", "r") as _test,
        open(data_path + "/train.csv", "r") as _train,
        open(data_path + "/val.csv", "r") as _val,
        open(data_path + "/data.csv", "w") as _data,
    ):
        data = csv.writer(_data)

        test = csv.reader(_test)
        data.writerow(next(test))  # write header

        train = csv.reader(_train)
        next(train)  # remove header

        val = csv.reader(_val)
        next(val)  # remove header

        i = 0
        for i, row in enumerate(test):
            data.writerow(row)

        test_end = i
        i += 1
        for i, row in enumerate(train, i):
            data.writerow(row)

        train_end = i
        i += 1
        for i, row in enumerate(val, i):
            data.writerow(row)

        val_end = i

    with open(data_path + "/splits.json", "w") as _splits:
        splits = [
            {
                "test": "0-" + str(test_end),
                "train": str(test_end + 1) + "-" + str(train_end),
                "val": str(train_end + 1) + "-" + str(val_end),
            }
        ]
        json.dump(splits, _splits, indent=4)
