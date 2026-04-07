"""
Core benchmarking logic for model routing.
Calls OpenRouter API, measures latency, calculates cost per token, handles stratified sampling.
"""

import os
import time
import asyncio
from typing import List, Dict, Tuple, Optional
import httpx
from dotenv import load_dotenv

from router import ModelTier, get_tier_for_task, calculate_cost, estimate_latency, MODEL_CONFIGS

# Load environment variables
load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")


class BenchmarkResult:
    """Stores results from a single benchmark run."""
    
    def __init__(self, task_type: str, task_text: str, tier: ModelTier,
                 latency_ms: float, cost: float, tokens_used: int,
                 accuracy_score: Optional[float] = None):
        self.task_type = task_type
        self.task_text = task_text
        self.tier = tier
        self.latency_ms = latency_ms
        self.cost = cost
        self.tokens_used = tokens_used
        self.accuracy_score = accuracy_score
        self.model_name = MODEL_CONFIGS[tier]["model"]


async def call_openrouter(task_text: str, model: str, api_key: str) -> Tuple[str, int]:
    """
    Call OpenRouter API with the given model.
    
    Args:
        task_text: The task description to process
        model: Model identifier
        api_key: API key for authentication
    
    Returns:
        Tuple of (response_text, token_count)
    """
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": task_text}
        ],
        "max_tokens": 512
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{OPENROUTER_BASE_URL}/chat/completions",
            headers=headers,
            json=payload,
            timeout=30.0
        )
        response.raise_for_status()
        data = response.json()
        
        response_text = data["choices"][0]["message"]["content"]
        token_count = data["usage"]["total_tokens"]
        
        return response_text, token_count


async def benchmark_task(task_text: str, task_type: str, tier: ModelTier,
                        dry_run: bool = False) -> BenchmarkResult:
    """
    Benchmark a single task with the specified tier.
    
    Args:
        task_text: The task description
        task_type: Type of task (e.g., bug_fix, feature, docs)
        tier: Model tier to use
        dry_run: If True, use mock values instead of API calls
    
    Returns:
        BenchmarkResult object
    """
    config = MODEL_CONFIGS[tier]
    token_estimate = len(task_text.split()) * 1.3  # Rough estimate
    
    if dry_run:
        # Mock values for dry-run mode.
        # Accuracy varies by task type: routine tasks (docs, refactor) survive
        # small-tier well; complex tasks (security, performance) need larger models.
        SMALL_ACCURACY: Dict[str, float] = {
            "bug_fix":     0.82,
            "feature":     0.78,
            "docs":        0.88,
            "refactor":    0.84,
            "performance": 0.66,
            "security":    0.58,
        }
        base_small = SMALL_ACCURACY.get(task_type, 0.72)
        if tier == ModelTier.LARGE:
            accuracy_score = min(1.0, base_small + 0.10)
        elif tier == ModelTier.MEDIUM:
            accuracy_score = min(1.0, base_small + 0.05)
        else:
            accuracy_score = base_small

        latency_ms = config["avg_latency_ms"] * (1 + len(task_text) / 1000)
        cost = calculate_cost(tier, int(token_estimate))
        tokens_used = int(token_estimate)
    else:
        # Real API call
        start_time = time.time()
        try:
            if not OPENROUTER_API_KEY:
                raise ValueError("OPENROUTER_API_KEY not set in environment")
            
            response_text, tokens_used = await call_openrouter(
                task_text, config["model"], OPENROUTER_API_KEY
            )
            latency_ms = (time.time() - start_time) * 1000
            cost = calculate_cost(tier, tokens_used)
            # Accuracy would need ground truth - use placeholder for now
            accuracy_score = None
        except Exception as e:
            # Fallback to estimates on error
            latency_ms = config["avg_latency_ms"]
            cost = calculate_cost(tier, int(token_estimate))
            tokens_used = int(token_estimate)
            accuracy_score = None
    
    return BenchmarkResult(
        task_type=task_type,
        task_text=task_text,
        tier=tier,
        latency_ms=latency_ms,
        cost=cost,
        tokens_used=tokens_used,
        accuracy_score=accuracy_score
    )


async def benchmark_dataset(tasks: List[Dict[str, str]], tier: ModelTier,
                           dry_run: bool = False) -> List[BenchmarkResult]:
    """
    Benchmark multiple tasks from a dataset.
    
    Args:
        tasks: List of task dictionaries with 'task_type' and 'task_text'
        tier: Model tier to use
        dry_run: If True, use mock values
    
    Returns:
        List of BenchmarkResult objects
    """
    results = []
    for task in tasks:
        result = await benchmark_task(
            task["task_text"],
            task["task_type"],
            tier,
            dry_run=dry_run
        )
        results.append(result)
    return results


def stratified_sample(tasks: List[Dict[str, str]], sample_size: int) -> List[Dict[str, str]]:
    """
    Perform stratified sampling on tasks by task_type.
    
    Args:
        tasks: List of all tasks
        sample_size: Number of samples to take
    
    Returns:
        Stratified sample of tasks
    """
    from collections import defaultdict
    
    # Group by task type
    groups = defaultdict(list)
    for task in tasks:
        groups[task["task_type"]].append(task)
    
    # Sample proportionally from each group
    sampled = []
    total_tasks = len(tasks)
    
    for task_type, group_tasks in groups.items():
        group_proportion = len(group_tasks) / total_tasks
        group_sample_size = max(1, int(sample_size * group_proportion))
        sampled.extend(group_tasks[:group_sample_size])
    
    return sampled[:sample_size]