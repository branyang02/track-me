"""Graph generation for productivity visualization."""

import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

logger = logging.getLogger(__name__)


def create_productivity_timeline(analysis_data: list[dict[str, Any]], output_path: Path) -> Path:
    """
    Create line chart showing productivity percentage over time.

    Args:
        analysis_data: List of analysis results from analysis.json
        output_path: Path to save the graph

    Returns:
        Path to the generated graph
    """
    if not analysis_data:
        logger.warning("No data for productivity timeline")
        return None

    # Extract timestamps and productive flags
    timestamps = []
    productive_values = []

    for entry in analysis_data:
        try:
            timestamp = datetime.fromisoformat(entry["timestamp"])
            productive = entry["analysis"].get("productive", False)

            timestamps.append(timestamp)
            productive_values.append(100 if productive else 0)
        except (KeyError, ValueError) as e:
            logger.warning(f"Skipping invalid entry: {e}")
            continue

    if not timestamps:
        logger.warning("No valid data for productivity timeline")
        return None

    # Create figure
    plt.figure(figsize=(10, 5))
    plt.style.use("seaborn-v0_8-darkgrid")

    # Plot productivity line
    plt.plot(
        timestamps,
        productive_values,
        marker="o",
        linewidth=2,
        markersize=5,
        color="#4CAF50",
        label="Productive",
    )

    # Calculate rolling average (5-point window)
    if len(productive_values) >= 5:
        window_size = 5
        rolling_avg = np.convolve(
            productive_values, np.ones(window_size) / window_size, mode="valid"
        )
        # Adjust timestamps for rolling average
        rolling_timestamps = timestamps[window_size - 1 :]
        plt.plot(
            rolling_timestamps,
            rolling_avg,
            linewidth=3,
            alpha=0.7,
            color="#2196F3",
            label="Trend (5-point avg)",
        )

    # Formatting
    plt.xlabel("Time", fontsize=12)
    plt.ylabel("Productivity (%)", fontsize=12)
    plt.title("Productivity Timeline", fontsize=14, fontweight="bold")
    plt.ylim(-5, 105)
    plt.grid(True, alpha=0.3)
    plt.legend(loc="best")

    # Format x-axis to show time nicely
    ax = plt.gca()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    plt.xticks(rotation=45)
    plt.tight_layout()

    # Save
    plt.savefig(output_path, format="jpeg", dpi=100)
    plt.close()

    logger.info(f"Productivity timeline saved to {output_path}")
    return output_path


def create_activity_breakdown(analysis_data: list[dict[str, Any]], output_path: Path) -> Path:
    """
    Create bar chart of activity categories.

    Args:
        analysis_data: List of analysis results from analysis.json
        output_path: Path to save the graph

    Returns:
        Path to the generated graph
    """
    if not analysis_data:
        logger.warning("No data for activity breakdown")
        return None

    # Count activities
    activity_counts = {}
    for entry in analysis_data:
        try:
            activity = entry["analysis"].get("activity", "Unknown")
            activity_counts[activity] = activity_counts.get(activity, 0) + 1
        except (KeyError, TypeError) as e:
            logger.warning(f"Skipping invalid entry: {e}")
            continue

    if not activity_counts:
        logger.warning("No valid data for activity breakdown")
        return None

    # Sort by count (descending)
    sorted_activities = sorted(activity_counts.items(), key=lambda x: x[1], reverse=True)
    activities, counts = zip(*sorted_activities)

    # Create figure
    plt.figure(figsize=(10, 5))
    plt.style.use("seaborn-v0_8-darkgrid")

    # Create bar chart
    colors = ["#4CAF50", "#2196F3", "#FFC107", "#FF5722", "#9C27B0"]
    bars = plt.bar(
        range(len(activities)),
        counts,
        color=[colors[i % len(colors)] for i in range(len(activities))],
        alpha=0.8,
        edgecolor="black",
        linewidth=1.5,
    )

    # Add value labels on bars
    for bar in bars:
        height = bar.get_height()
        plt.text(
            bar.get_x() + bar.get_width() / 2.0,
            height,
            f"{int(height)}",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )

    # Formatting
    plt.xlabel("Activity Type", fontsize=12)
    plt.ylabel("Count", fontsize=12)
    plt.title("Activity Breakdown", fontsize=14, fontweight="bold")
    plt.xticks(range(len(activities)), activities, rotation=45, ha="right")
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    # Save
    plt.savefig(output_path, format="jpeg", dpi=100)
    plt.close()

    logger.info(f"Activity breakdown saved to {output_path}")
    return output_path


def create_engagement_heatmap(analysis_data: list[dict[str, Any]], output_path: Path) -> Path:
    """
    Create heatmap of engagement levels over time.

    Args:
        analysis_data: List of analysis results from analysis.json
        output_path: Path to save the graph

    Returns:
        Path to the generated graph
    """
    if not analysis_data:
        logger.warning("No data for engagement heatmap")
        return None

    # Define engagement levels and their numeric values
    engagement_levels = {
        "Highly engaged": 3,
        "Moderately engaged": 2,
        "Minimally engaged": 1,
        "Not present": 0,
    }

    # Extract timestamps and engagement
    time_engagement = []
    for entry in analysis_data:
        try:
            timestamp = datetime.fromisoformat(entry["timestamp"])
            engagement = entry["analysis"].get("engagement", "Unknown")
            engagement_value = engagement_levels.get(engagement, 0)

            time_engagement.append((timestamp, engagement, engagement_value))
        except (KeyError, ValueError) as e:
            logger.warning(f"Skipping invalid entry: {e}")
            continue

    if not time_engagement:
        logger.warning("No valid data for engagement heatmap")
        return None

    # Sort by timestamp
    time_engagement.sort(key=lambda x: x[0])

    # Group into 30-minute buckets
    if len(time_engagement) < 2:
        logger.warning("Not enough data points for heatmap")
        return None

    start_time = time_engagement[0][0]
    end_time = time_engagement[-1][0]

    # Create bucket structure
    # Rows: engagement levels (4 levels)
    # Columns: time buckets (30-min intervals)
    duration_minutes = (end_time - start_time).total_seconds() / 60
    num_buckets = max(1, int(duration_minutes / 30) + 1)

    # Initialize heatmap matrix
    heatmap_data = np.zeros((4, num_buckets))
    engagement_names = ["Not present", "Minimally engaged", "Moderately engaged", "Highly engaged"]

    # Fill heatmap
    for timestamp, engagement, value in time_engagement:
        minutes_elapsed = (timestamp - start_time).total_seconds() / 60
        bucket_idx = min(int(minutes_elapsed / 30), num_buckets - 1)

        # Increment the corresponding engagement level
        if value >= 0 and value < 4:
            heatmap_data[value, bucket_idx] += 1

    # Create figure
    plt.figure(figsize=(10, 5))

    # Create heatmap
    im = plt.imshow(heatmap_data, cmap="YlGnBu", aspect="auto", interpolation="nearest")

    # Add colorbar
    cbar = plt.colorbar(im)
    cbar.set_label("Frequency", rotation=270, labelpad=15)

    # Formatting
    plt.xlabel("Time (30-min intervals)", fontsize=12)
    plt.ylabel("Engagement Level", fontsize=12)
    plt.title("Engagement Heatmap", fontsize=14, fontweight="bold")

    # Set y-axis labels
    plt.yticks(range(4), engagement_names)

    # Set x-axis labels (show time for each bucket)
    x_labels = []
    for i in range(num_buckets):
        bucket_time = start_time + timedelta(minutes=i * 30)
        x_labels.append(bucket_time.strftime("%H:%M"))

    # Show every nth label to avoid crowding
    step = max(1, num_buckets // 10)
    plt.xticks(
        range(0, num_buckets, step), [x_labels[i] for i in range(0, num_buckets, step)], rotation=45
    )

    plt.tight_layout()

    # Save
    plt.savefig(output_path, format="jpeg", dpi=100)
    plt.close()

    logger.info(f"Engagement heatmap saved to {output_path}")
    return output_path


def generate_session_graphs(session) -> dict[str, Path]:
    """
    Generate all three visualization graphs for a session.

    Args:
        session: Session object containing analysis data

    Returns:
        Dictionary mapping graph names to their file paths
    """
    # Create graphs directory
    graphs_dir = session.session_dir / "graphs"
    graphs_dir.mkdir(exist_ok=True)

    # Load analysis data
    try:
        import json

        with open(session.analysis_file, "r") as f:
            analysis_data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        logger.error(f"Failed to load analysis data: {e}")
        return {}

    if not analysis_data:
        logger.warning("No analysis data available for graph generation")
        return {}

    # Generate graphs
    graph_paths = {}

    # 1. Productivity timeline
    try:
        timeline_path = graphs_dir / "productivity_timeline.jpg"
        result = create_productivity_timeline(analysis_data, timeline_path)
        if result:
            graph_paths["productivity_timeline"] = result
    except Exception as e:
        logger.error(f"Failed to create productivity timeline: {e}")

    # 2. Activity breakdown
    try:
        breakdown_path = graphs_dir / "activity_breakdown.jpg"
        result = create_activity_breakdown(analysis_data, breakdown_path)
        if result:
            graph_paths["activity_breakdown"] = result
    except Exception as e:
        logger.error(f"Failed to create activity breakdown: {e}")

    # 3. Engagement heatmap
    try:
        heatmap_path = graphs_dir / "engagement_heatmap.jpg"
        result = create_engagement_heatmap(analysis_data, heatmap_path)
        if result:
            graph_paths["engagement_heatmap"] = result
    except Exception as e:
        logger.error(f"Failed to create engagement heatmap: {e}")

    logger.info(f"Generated {len(graph_paths)} graphs")
    return graph_paths
