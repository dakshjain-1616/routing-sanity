"""
Tier routing simulation for model selection.
Handles small/medium/large tier logic, cost calculations, and latency estimates.
"""

from typing import Dict, Tuple
from enum import Enum


class ModelTier(Enum):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


# Model configurations per tier
MODEL_CONFIGS: Dict[ModelTier, Dict[str, any]] = {
    ModelTier.SMALL: {
        "model": "qwen/qwen3-14b:free",
        "cost_per_1k_tokens": 0.0,  # Free tier
        "avg_latency_ms": 500,
        "max_context": 8192,
    },
    ModelTier.MEDIUM: {
        "model": "qwen/qwen-32b",
        "cost_per_1k_tokens": 0.002,
        "avg_latency_ms": 1200,
        "max_context": 32768,
    },
    ModelTier.LARGE: {
        "model": "qwen/qwen-max",
        "cost_per_1k_tokens": 0.01,
        "avg_latency_ms": 2500,
        "max_context": 128000,
    },
}


def get_tier_for_task(task_length: int, complexity: str = "medium") -> ModelTier:
    """
    Determine the appropriate model tier based on task characteristics.
    
    Args:
        task_length: Number of tokens in the task
        complexity: Task complexity level (low, medium, high)
    
    Returns:
        Recommended ModelTier
    """
    if task_length < 2000 or complexity == "low":
        return ModelTier.SMALL
    elif task_length < 10000 or complexity == "medium":
        return ModelTier.MEDIUM
    else:
        return ModelTier.LARGE


def calculate_cost(tier: ModelTier, token_count: int) -> float:
    """
    Calculate the cost for processing a task with a given tier.
    
    Args:
        tier: Model tier to use
        token_count: Number of tokens to process
    
    Returns:
        Cost in USD
    """
    config = MODEL_CONFIGS[tier]
    return (token_count / 1000) * config["cost_per_1k_tokens"]


def estimate_latency(tier: ModelTier, token_count: int) -> float:
    """
    Estimate latency for processing a task with a given tier.
    
    Args:
        tier: Model tier to use
        token_count: Number of tokens to process
    
    Returns:
        Estimated latency in milliseconds
    """
    config = MODEL_CONFIGS[tier]
    base_latency = config["avg_latency_ms"]
    # Latency scales with token count
    token_factor = 1 + (token_count / config["max_context"]) * 0.5
    return base_latency * token_factor


def get_tier_info(tier: ModelTier) -> Dict[str, any]:
    """
    Get configuration info for a model tier.
    
    Args:
        tier: Model tier
    
    Returns:
        Dictionary with model config
    """
    return MODEL_CONFIGS[tier].copy()


def compare_tiers(token_count: int) -> Dict[str, Dict[str, any]]:
    """
    Compare all tiers for a given task size.
    
    Args:
        token_count: Number of tokens in task
    
    Returns:
        Dictionary with tier comparisons
    """
    results = {}
    for tier in ModelTier:
        config = MODEL_CONFIGS[tier]
        results[tier.value] = {
            "model": config["model"],
            "cost": calculate_cost(tier, token_count),
            "latency_ms": estimate_latency(tier, token_count),
            "max_context": config["max_context"],
        }
    return results