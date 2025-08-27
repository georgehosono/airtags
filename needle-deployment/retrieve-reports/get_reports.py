import csv
import sys
import subprocess


def run_retrieve_reports(start_time, ikm, id):
    args = [
        "target/release/retrieve-reports",
        "--start-time",
        start_time,
        "--identifier",
        id,
        "--output",
        f"data/{id}_data.geojson",
        ikm,
        "0",
    ]
    print(" ".join(args))
    subprocess.run(args)


if __name__ == "__main__":
    filename = sys.argv[1]
    subprocess.run(["cargo", "build", "--release"])
    with open(filename, "r") as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            run_retrieve_reports(row[1], row[0], row[2])
