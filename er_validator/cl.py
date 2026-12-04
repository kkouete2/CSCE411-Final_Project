"""Command-line interface: convert, validate, make-tests, evaluate."""
import argparse
import json
import os
import sys

from . import model
from .evaluate import load_cases, save_cases, run, metrics, write_outputs, _md_table
from .injector import generate_cases
from .sql_converter import sql_to_schema
from .validator import validate, MODES