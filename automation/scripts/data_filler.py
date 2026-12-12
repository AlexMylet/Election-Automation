#!/usr/bin/python

"""
This allows filling out all the templates for the current election for which we have the correct data.
"""

import os
from dataclasses import asdict
from pathlib import Path
from typing import Callable

from data_model import ElectionDataWithStrings
from data_parser import parse_data_from_paths, write_template_if_have_data
from election_abbr import ELECTION_FILE_EXTENSION, get_election_abbreviation
from templates import create_templates

RO_DIRECTORY = Path(os.getcwd())


def setup(DATA_FILE: Path, CANDIDATE_FOLDER: Path | None):
    # Complain to the user if DATA_FILE does not exist
    if not os.path.exists(DATA_FILE):
        raise Exception(f"Election data file does not exist (should be at {DATA_FILE})")

    # Ensure output directories exists
    os.makedirs(RO_DIRECTORY / "output" / get_election_abbreviation(), exist_ok=True)
    os.makedirs(RO_DIRECTORY / "latex-out" / get_election_abbreviation(), exist_ok=True)

    # Create symlinks
    try:
        # if candidate folder exists, symlink to it
        if CANDIDATE_FOLDER is not None:
            os.symlink(
                CANDIDATE_FOLDER,
                RO_DIRECTORY
                / "latex-out"
                / get_election_abbreviation()
                / get_election_abbreviation(),
                target_is_directory=True,
            )
    except FileExistsError:
        print("Candidate folder symlink already exists (this is fine)")

    # Symlink to the logo and class
    for file_name in ["logo.png", "header-footer.cls"]:
        try:
            os.symlink(
                RO_DIRECTORY / "latex-templates" / file_name,
                RO_DIRECTORY / "latex-out" / get_election_abbreviation() / file_name,
            )
        except FileExistsError:
            print(
                f"Latex template file {file_name} symlink already exists (this is fine)"
            )


def checker(keys: list[str]) -> Callable[[ElectionDataWithStrings], bool]:
    def inner(data: ElectionDataWithStrings) -> bool:
        as_dict = asdict(data)
        return all(as_dict[key] is not None for key in keys)

    return inner


def main(
    DATA_FILE: Path,
    POSITIONS_FILE: Path,
    RESTRICTIONS_FILE: Path,
    DESCRIPTIONS_DIR: Path,
    CANDIDATE_FILE: Path | None,
):
    election_data = parse_data_from_paths(
        DATA_FILE,
        POSITIONS_FILE,
        RESTRICTIONS_FILE,
        DESCRIPTIONS_DIR,
        CANDIDATE_FILE,
        get_election_abbreviation(),
    )
    for template in create_templates(RO_DIRECTORY, get_election_abbreviation()):
        if election_data.type in template.elections:
            try:
                success = write_template_if_have_data(
                    election_data,
                    template.input_location,
                    template.output_location,
                    can_fill_checker=checker(template.required_values),
                    overwrite=True,
                    use_latex_strings=template.is_latex,
                )
                if not success:
                    print(
                        f"Skipped: {template.input_location.name if isinstance(template.input_location, Path) else template.input_location}"
                    )
                else:
                    print(f"Created: {template.output_location}")
            except (
                FileExistsError
            ) as e:  # Won't happen due to True above for overwrite, but just in case
                print(f"File already exists: {e}")


def data_filler():

    DATA_FILE = (
        RO_DIRECTORY
        / "elections"
        / f"election-{get_election_abbreviation()}.{ELECTION_FILE_EXTENSION}"
    )
    POSITIONS_FILE = RO_DIRECTORY / "positions" / "positions.json"
    RESTRICTIONS_FILE = RO_DIRECTORY / "sjc-restrictions.json"
    DESCRIPTIONS_DIR = RO_DIRECTORY / "positions" / "descriptions"
    CANDIDATE_FILE = (
        RO_DIRECTORY / "elections" / f"candidates-{get_election_abbreviation()}.json"
    )
    if not os.path.exists(CANDIDATE_FILE):
        CANDIDATE_FILE = None  # pyright: ignore[reportConstantRedefinition]
    CANDIDATE_FOLDER = (
        RO_DIRECTORY / "elections" / f"{get_election_abbreviation()}-candidates"
    )
    if not os.path.exists(CANDIDATE_FOLDER):
        CANDIDATE_FOLDER = None  # pyright: ignore[reportConstantRedefinition]
    setup(DATA_FILE, CANDIDATE_FOLDER)
    main(DATA_FILE, POSITIONS_FILE, RESTRICTIONS_FILE, DESCRIPTIONS_DIR, CANDIDATE_FILE)


if __name__ == "__main__":
    data_filler()
