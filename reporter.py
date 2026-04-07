"""
Reporter module for CSV output and terminal summary printing.
Outputs routing optimization table with required columns.
"""

import csv
import os
from typing import List, Dict, Optional
from collections import defaultdict

from benchmark import BenchmarkResult
from router import ModelTier, MODEL_CONFIGS, compare_tiers


def write_csv_report(results: List[BenchmarkResult], output_path: str) -> None:
    """
    Write benchmark results to CSV file.
    
    Args:
        results: List of BenchmarkResult objects
        output_path: Path to output CSV file
    """
    # Aggregate by task_type
    task_type_stats = defaultdict(lambda: {
        "latency_ms": [],
        "cost": [],
        "accuracy_scores": [],
        "tier_counts": defaultdict(int)
    })

    for result in results:
        stats = task_type_stats[result.task_type]
        stats["latency_ms"].append(result.latency_ms)
        stats["cost"].append(result.cost)
        stats["tier_counts"][result.tier.value] += 1
        if result.accuracy_score is not None:
            stats["accuracy_scores"].append(result.accuracy_score)
    
    # Determine recommended model per task type
    rows = []
    for task_type, stats in task_type_stats.items():
        avg_latency = sum(stats["latency_ms"]) / len(stats["latency_ms"])
        avg_cost = sum(stats["cost"]) / len(stats["cost"])
        
        # Recommend based on most used tier
        most_used_tier = max(stats["tier_counts"], key=stats["tier_counts"].get)
        recommended_model = MODEL_CONFIGS[ModelTier(most_used_tier)]["model"]
        
        # Calculate cost delta from baseline (SMALL tier)
        baseline_cost = MODEL_CONFIGS[ModelTier.SMALL]["cost_per_1k_tokens"]
        current_cost = MODEL_CONFIGS[ModelTier(most_used_tier)]["cost_per_1k_tokens"]
        cost_delta = current_cost - baseline_cost

        # Accuracy impact: derived from avg accuracy_score vs large-tier baseline (0.85)
        scores = stats["accuracy_scores"]
        if scores:
            avg_score = sum(scores) / len(scores)
            LARGE_BASELINE = 0.85
            if avg_score >= LARGE_BASELINE * 0.97:
                accuracy_impact = "neutral"       # within 3 % of large-tier → no loss
            elif avg_score >= LARGE_BASELINE * 0.88:
                accuracy_impact = "minor drop"    # 3–12 % below large-tier
            else:
                accuracy_impact = "degraded"      # >12 % below large-tier
        else:
            accuracy_impact = "neutral"
        
        rows.append({
            "task_type": task_type,
            "recommended_model": recommended_model,
            "latency_ms": round(avg_latency, 2),
            "cost_delta": round(cost_delta, 6),
            "accuracy_impact": accuracy_impact
        })
    
    # Write CSV
    with open(output_path, 'w', newline='') as f:
        fieldnames = ["task_type", "recommended_model", "latency_ms", "cost_delta", "accuracy_impact"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def print_summary(results: List[BenchmarkResult], tier: ModelTier) -> None:
    """
    Print terminal summary of benchmark results.
    
    Args:
        results: List of BenchmarkResult objects
        tier: Model tier used
    """
    print("\n" + "=" * 60)
    print("BENCHMARK SUMMARY")
    print("=" * 60)
    
    total_tasks = len(results)
    avg_latency = sum(r.latency_ms for r in results) / total_tasks
    total_cost = sum(r.cost for r in results)
    avg_tokens = sum(r.tokens_used for r in results) / total_tasks
    
    print(f"Model Tier: {tier.value}")
    print(f"Model: {MODEL_CONFIGS[tier]['model']}")
    print(f"Total Tasks: {total_tasks}")
    print(f"Average Latency: {avg_latency:.2f} ms")
    print(f"Total Cost: ${total_cost:.6f}")
    print(f"Average Tokens: {avg_tokens:.1f}")
    
    # By task type
    print("\nBy Task Type:")
    task_types = defaultdict(list)
    for result in results:
        task_types[result.task_type].append(result)
    
    for task_type, type_results in sorted(task_types.items()):
        avg_lat = sum(r.latency_ms for r in type_results) / len(type_results)
        avg_cost = sum(r.cost for r in type_results) / len(type_results)
        print(f"  {task_type}: {len(type_results)} tasks, "
              f"avg latency {avg_lat:.2f}ms, avg cost ${avg_cost:.6f}")
    
    print("=" * 60)


def print_dry_run_matrix() -> None:
    """
    Print mock routing matrix for dry-run mode.
    """
    print("\n" + "=" * 60)
    print("MOCK ROUTING MATRIX (Dry Run)")
    print("=" * 60)
    
    print("\nTier Comparison:")
    print("-" * 60)
    
    for tier in ModelTier:
        config = MODEL_CONFIGS[tier]
        print(f"\n{tier.value.upper()} Tier:")
        print(f"  Model: {config['model']}")
        print(f"  Cost per 1K tokens: ${config['cost_per_1k_tokens']}")
        print(f"  Avg Latency: {config['avg_latency_ms']} ms")
        print(f"  Max Context: {config['max_context']} tokens")
    
    print("\n" + "=" * 60)
    print("Note: Dry run mode - no API calls made")
    print("=" * 60)


def print_routing_table(csv_path: str) -> None:
    """
    Print the routing optimization table from CSV.
    
    Args:
        csv_path: Path to the CSV file
    """
    print("\n" + "=" * 60)
    print("ROUTING OPTIMIZATION TABLE")
    print("=" * 60)
    
    with open(csv_path, 'r') as f:
        reader = csv.DictReader(f)
        print(f"\nColumns: {', '.join(reader.fieldnames)}")
        print("-" * 60)
        
        for row in reader:
            print(f"Task Type: {row['task_type']}")
            print(f"  Recommended Model: {row['recommended_model']}")
            print(f"  Latency: {row['latency_ms']} ms")
            print(f"  Cost Delta: ${row['cost_delta']}")
            print(f"  Accuracy Impact: {row['accuracy_impact']}")
            print()
    
    print("=" * 60)