#!/usr/bin/env python3
"""
routing-sanity CLI tool for benchmarking dev tasks across model tiers.
Measures latency, cost per token, and task accuracy.
"""

import argparse
import asyncio
import os
import sys
import csv
from typing import List, Dict

import pandas as pd
from dotenv import load_dotenv

from router import ModelTier, get_tier_for_task, compare_tiers
from benchmark import benchmark_task, benchmark_dataset, stratified_sample
from reporter import write_csv_report, print_summary, print_dry_run_matrix, print_routing_table

# Load environment variables
load_dotenv()


def load_dataset(csv_path: str) -> List[Dict[str, str]]:
    """
    Load tasks from CSV file.
    
    Args:
        csv_path: Path to CSV file
    
    Returns:
        List of task dictionaries
    
    Raises:
        FileNotFoundError: If CSV file doesn't exist
    """
    if not os.path.exists(csv_path):
        print(f"Error: CSV not found: {csv_path}", file=sys.stderr)
        sys.exit(1)
    
    df = pd.read_csv(csv_path)
    
    if 'task_type' not in df.columns:
        print("Error: CSV must contain 'task_type' column", file=sys.stderr)
        sys.exit(1)
    
    if 'task_text' not in df.columns:
        print("Error: CSV must contain 'task_text' column", file=sys.stderr)
        sys.exit(1)
    
    tasks = []
    for _, row in df.iterrows():
        tasks.append({
            "task_type": row["task_type"],
            "task_text": row["task_text"]
        })
    
    return tasks


async def run_benchmark(tasks: List[Dict[str, str]], tier: ModelTier,
                       dry_run: bool = False, output_csv: str = "output.csv") -> None:
    """
    Run benchmark on tasks and generate report.
    
    Args:
        tasks: List of tasks to benchmark
        tier: Model tier to use
        dry_run: If True, use mock values
        output_csv: Path for output CSV
    """
    if dry_run:
        print_dry_run_matrix()
        
        # Generate mock results for CSV
        mock_results = []
        for task in tasks:
            result = await benchmark_task(
                task["task_text"],
                task["task_type"],
                tier,
                dry_run=True
            )
            mock_results.append(result)
        
        write_csv_report(mock_results, output_csv)
        print_summary(mock_results, tier)
        print_routing_table(output_csv)
    else:
        print(f"Benchmarking {len(tasks)} tasks with {tier.value} tier...")
        results = await benchmark_dataset(tasks, tier, dry_run=False)
        
        write_csv_report(results, output_csv)
        print_summary(results, tier)
        print_routing_table(output_csv)


async def compare_all_tiers(tasks: List[Dict[str, str]], dry_run: bool = False) -> None:
    """
    Compare all model tiers on the dataset.
    
    Args:
        tasks: List of tasks
        dry_run: If True, use mock values
    """
    print("Comparing all tiers...")
    
    for tier in ModelTier:
        print(f"\n--- {tier.value.upper()} TIER ---")
        await run_benchmark(tasks, tier, dry_run=dry_run,
                           output_csv=f"output_{tier.value}.csv")


def main():
    parser = argparse.ArgumentParser(
        description="routing-sanity: Benchmark dev tasks across model tiers",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "--dataset",
        type=str,
        default="data/pr_descriptions.csv",
        help="Path to CSV file with task descriptions (default: data/pr_descriptions.csv)"
    )
    
    parser.add_argument(
        "--compare-tiers",
        type=str,
        choices=["all", "small", "medium", "large"],
        default=None,
        help="Compare specific tier(s): all, small, medium, or large"
    )
    
    parser.add_argument(
        "--tier",
        type=str,
        choices=["small", "medium", "large"],
        default="small",
        help="Model tier to use (default: small)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run in dry-run mode (mock values, no API calls)"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        default="output.csv",
        help="Output CSV file path (default: output.csv)"
    )
    
    parser.add_argument(
        "--sample-size",
        type=int,
        default=None,
        help="Number of samples to use (default: all)"
    )
    
    args = parser.parse_args()
    
    # Load dataset
    tasks = load_dataset(args.dataset)
    print(f"Loaded {len(tasks)} tasks from {args.dataset}")
    
    # Stratified sampling if requested
    if args.sample_size and args.sample_size < len(tasks):
        tasks = stratified_sample(tasks, args.sample_size)
        print(f"Sampled {len(tasks)} tasks using stratified sampling")
    
    # Run benchmark
    if args.compare_tiers == "all":
        asyncio.run(compare_all_tiers(tasks, dry_run=args.dry_run))
    else:
        tier = ModelTier(args.compare_tiers if args.compare_tiers else args.tier)
        asyncio.run(run_benchmark(tasks, tier, dry_run=args.dry_run,
                                  output_csv=args.output))


if __name__ == "__main__":
    main()