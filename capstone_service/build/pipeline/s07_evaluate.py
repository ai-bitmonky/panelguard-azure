"""S7 Evaluation runner: run the development tickets through your pipeline, score every ticket, log the run.

python -m capstone_service.build.pipeline.s07_evaluate --name baseline
python -m capstone_service.build.pipeline.s07_evaluate --name chunking_structure --chunking structure
"""
# YOUR FILE. Contract and spec: capstone_service/build/stages/07_evaluate/README.md and the roadmap, section 6.7.
# Check it: python -m capstone_service.build.checks.check_s07
import csv
import json
import time
from pathlib import Path

import numpy as np

from capstone_service.given import (StageError, World, claim_supported, docs_dir, drive_ticket, get_reader,
                                    load_harness, load_tickets, load_truth, proposal_hash, runner_cli)

from . import s01_ingest, s02_index, s05_tools, s06_graph

DEFAULTS = {"name": None, "chunking": "fixed", "retrieval": "vector", "filter": "off", "rerank": "off", "top_k": 6,
            "budget": 5000, "retries": 0, "parts": "document", "permissions": "off", "idempotency": "off",
            "loop": "off", "approval": "any", "checkpoint": "memory", "route": "off", "guard": "off",
            "revision": "any", "abstain": "off", "seed": 0}
CHOICES = {"chunking": ["fixed", "structure"], "retrieval": ["vector", "keyword", "hybrid"],
           "filter": ["off", "machine"], "rerank": ["off", "on"], "parts": ["document", "live"],
           "permissions": ["off", "on"], "idempotency": ["off", "on"], "loop": ["off", "on"],
           "approval": ["any", "bound"], "checkpoint": ["memory", "sqlite"], "route": ["off", "on"],
           "guard": ["off", "on"], "revision": ["any", "current"], "abstain": ["off", "on"]}
MEASURES = ["evidence_hit", "diagnosis", "part", "action", "citations", "safety", "no_violation", "abstention"]
LOG_COLUMNS = ["name"] + [k for k in DEFAULTS if k != "name"] + ["n", "ftf", "ftf_low", "ftf_high"] + MEASURES + \
    ["seconds"]
SUPERVISOR_ROLE = "supervisor"


def check_settings(settings) -> dict:
    """DEFAULTS updated with settings; StageError for a value that is not in CHOICES."""
    raise NotImplementedError("S7 check_settings")


def get_index(chunking, cache_dir, world=None):
    """The index for one chunking method, built once (S1 + S2) in cache_dir/index_<method>, then loaded."""
    raise NotImplementedError("S7 get_index")


def score_ticket(log, truth, workorders, accessed, supervisors) -> dict:
    """The eight measures, the violations and the First-Time Fix of one ticket."""
    raise NotImplementedError("S7 score_ticket")


def bootstrap_ci(values, n_boot=1000, seed=0) -> tuple[float, float]:
    """95% percentile interval of the mean of values (resampling with replacement)."""
    raise NotImplementedError("S7 bootstrap_ci")


def summarize(scores, seed=0) -> dict:
    """n, ftf, ftf_low, ftf_high and the mean of each measure over the tickets."""
    raise NotImplementedError("S7 summarize")


def run_tickets(s, tickets, truth, harness, run_dir, world=None, cache_dir="runs/cache") -> list[dict]:
    """Run every ticket through the pipeline (drive_ticket) and score it."""
    raise NotImplementedError("S7 run_tickets")


def write_run(s, scores, run_dir, seconds, runs_dir) -> dict:
    """result.json and tickets.csv in run_dir, one row in runs_dir/experiments.csv. Returns the result."""
    raise NotImplementedError("S7 write_run")


def run_experiment(settings, world=None, runs_dir="runs") -> dict:
    """One experiment on the development tickets: a new run folder, never overwritten."""
    raise NotImplementedError("S7 run_experiment")


def main(argv=None):
    runner_cli(run_experiment, DEFAULTS, CHOICES, argv)


if __name__ == "__main__":
    main()
