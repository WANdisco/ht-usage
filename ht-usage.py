#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright © Cirata 2025
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import sys
import os
import subprocess
import shutil
import json

from datetime import datetime, timezone
from argparse import ArgumentParser
from pathlib import Path


__version__ = "1.0"



def check_supported_python_version():
    if sys.version_info < (3, 6):
        exit(f"Unsupported Python version must be version 3.6 or above")


def get_summary_json(args):
    return args.storage_directory + "/stats/summary.json"


def collect_summary(args, output):
    summary_json = get_summary_json(args)
    full_path = Path(summary_json).resolve()
    print(f"Collecting usage from '{full_path}'.")
    path_string = f"Path: {full_path}\n"
    output.write(path_string.encode())
    output.write("Usage: ".encode())
    # Copy the summary.json into the output
    with open(full_path, "rb") as source:
        shutil.copyfileobj(source, output)
    output.write("\n".encode())


def get_filename(now):
    now_fmt = now.strftime("%Y%m%d-%H%M%S")
    filename = f"ht-usage-{now_fmt}"
    return filename


# Collect the MAC addresses of the system as a unique id
def get_mac_address(output):
    ip_path = shutil.which("ip")
    if not ip_path:
        raise Exception("Failed to find the 'ip' command to collect MAC addresses.")

    print(f"Using ip command '{ip_path}' to collect system MAC addresses.")
    command = [ip_path, "-j", "link", "show"]
    ret = subprocess.run(command, capture_output=True, text=True)
    if ret.returncode != 0:
        command_string = " ".join(command)
        raise Exception(f"Failed to execute '{command_string}', '{ret.stderr}'")

    ip_output = json.loads(ret.stdout)
    for dev in ip_output:
        if dev["address"] == "00:00:00:00:00:00":
            continue
        dev_mac = f"{dev['ifname']}: {dev['address']}\n"
        output.write(dev_mac.encode())


def check_args(args):
    if not os.path.isdir(args.storage_directory):
        sys.exit(f"Storage directory '{args.storage_directory}' must be a directory.")
    if not os.access(args.storage_directory, os.R_OK, effective_ids=True):
        sys.exit(f"Storage directory '{args.storage_directory}' must be readable.")

    summary_json = get_summary_json(args)
    if not os.path.isfile(summary_json):
        sys.exit(f"summary.json file '{summary_json}' does not exist.")
    if not os.access(summary_json, os.R_OK, effective_ids=True):
        sys.exit(f"summary.json file '{summary_json}' is not readable.")


def create_parser():
    parser = ArgumentParser()
    parser.add_argument(
        "-s",
        "--storage-directory",
        required=True,
        help="Storage directory holding stats/summary.json file.",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
        help="Show program's version number and exit.",
    )
    return parser.parse_args()


def main():
    now = datetime.now(timezone.utc)
    check_supported_python_version()
    args = create_parser()
    check_args(args)
    output_file = get_filename(now)
    print(f"Writing usage to '{output_file}'.")
    try:
        with open(output_file, "wb", buffering=0) as output:
            timestamp_str = now.strftime("Timestamp: %Y-%m-%d %H:%M:%S\n")
            output.write(timestamp_str.encode())
            get_mac_address(output)
            collect_summary(args, output)
    except Exception as exception:
        print(f"Deleting '{output_file}'.")
        os.remove(output_file)
        sys.exit(f"Error: '{exception}'")


if __name__ == "__main__":
    main()
