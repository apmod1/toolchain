#!/usr/bin/env python3
"""Runs the P14/P16/P17 mutants of pt_mutate.py against PerTokenForeignCounterTest only (the class that holds the new tests)."""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("pt", "/home/vboxuser/toolchain/pt_mutate.py")
pt = importlib.util.module_from_spec(spec); spec.loader.exec_module(pt)
pt.m.CLASSES = ["com.example.PerTokenForeignCounterTest"]
results = sys.argv[1]; os.makedirs(results, exist_ok=True)
for job in sys.argv[2:]:
    pt.m.one(job, 1, results)
