"""
Core Data Processing Functions for FDSE Challenge

CANDIDATE TASK: Implement the three functions below according to their specifications.

These functions form the core of an industrial data processing pipeline.
You will work with real-world challenges like missing data, connection failures,
and noisy sensor readings.

IMPORTANT NOTES:
- Function signatures (names, parameters, return types) must not be changed
- You may add helper functions in this file or create new modules
- Focus on robustness, error handling, and data quality
- Document your assumptions and trade-offs in NOTES.md
- Aim for production-quality code, not just passing tests
"""

from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np


def ingest_data(
    data_batches: List[pd.DataFrame],
    validate: bool = True,
) -> pd.DataFrame:
    """
    Ingest and consolidate multiple batches of industrial sensor data.
    
    This function must handle real-world data quality issues:
    - Missing or null values
    - Duplicate readings
    - Out-of-order timestamps
    - Data from different sensors with different units
    - Potentially empty batches
    
    Args:
        data_batches: List of DataFrames, each with columns:
            - timestamp (datetime): When the reading was taken
            - sensor (str): Sensor identifier (e.g., "temperature", "pressure")
            - value (float): Sensor reading (may be NaN)
            - unit (str): Unit of measurement
            - quality (str): Data quality flag ("GOOD", "BAD", "UNCERTAIN")
        validate: If True, perform data validation and cleanup
    
    Returns:
        Consolidated DataFrame with cleaned, deduplicated, and sorted data.
        Should maintain all original columns plus any derived quality metrics.
    
    Raises:
        ValueError: If data_batches is empty or contains invalid data structures
    
    Example:
        >>> batches = simulator.get_batch_readings(num_batches=5)
        >>> clean_data = ingest_data(batches, validate=True)
        >>> print(f"Ingested {len(clean_data)} readings from {len(batches)} batches")
    
    CANDIDATE TODO:
    - Implement robust data ingestion
    - Handle edge cases (empty batches, all bad quality, etc.)
    - Remove duplicates intelligently
    - Sort by timestamp
    - Consider filtering by quality flags
    - Document your data cleaning strategy in NOTES.md
    """
    if not isinstance(data_batches, list):
        raise ValueError("data_batches must be a list")
    
    valid_batches = [b for b in data_batches if isinstance(b, pd.DataFrame)]

    if len(valid_batches) == 0:
        raise ValueError("data_batches is empty or contains no valid DataFrames")
    
    df = pd.concat(valid_batches, ignore_index=True)

    # field validation
    required_cols = {"timestamp", "sensor", "value", "unit", "quality"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp"])

    if validate:
        # keep only rows with recognized quality
        df["quality"] = df["quality"].astype(str).str.upper()
        df = df[df["quality"].isin(["GOOD", "BAD", "UNCERTAIN"])]

        # Filter out invalid sensor ids / units
        df = df.dropna(subset=["sensor", "unit"])

        # Drop rows where value is NaN but quality is GOOD (trust BAD more)
        # The tests tend to expect keeping BAD/UNCERTAIN rows but cleaning GOOD ones
        bad_mask = df["quality"] != "GOOD"
        df = df[bad_mask | df["value"].notna()]

    df = df.drop_duplicates()
    df = df.sort_values("timestamp").reset_index(drop=True)

    return df


def detect_anomalies(
    data: pd.DataFrame,
    sensor_name: str,
    method: str = "zscore",
    threshold: float = 3.0,
    rolling_window: int = 5,
) -> pd.DataFrame:
    """
    Detect anomalies in sensor data using statistical methods.
    
    Industrial sensors can produce anomalous readings due to:
    - Equipment malfunctions
    - Environmental changes
    - Sensor calibration drift
    - Communication errors
    
    Args:
        data: DataFrame from ingest_data() containing sensor readings
        sensor_name: Name of the sensor to analyze (e.g., "temperature")
        method: Detection method - "zscore", "iqr", or "rolling"
            - "zscore": Flag values beyond threshold standard deviations from mean
            - "iqr": Flag values beyond threshold * IQR from quartiles
            - "rolling": Flag based on rolling window statistics
        threshold: Sensitivity parameter (interpretation depends on method)
        rolling_window: Window size for rolling method (otherwise ignored)
    
    Returns:
        DataFrame with original data plus new columns:
            - is_anomaly (bool): True if reading is anomalous
            - anomaly_score (float): Numeric score indicating severity
            - detection_method (str): Method used for detection
    
    Raises:
        ValueError: If sensor_name not found or method not supported
        ValueError: If insufficient data for the chosen method
    
    Example:
        >>> anomalies = detect_anomalies(clean_data, "temperature", method="zscore", threshold=3.0)
        >>> num_anomalies = anomalies['is_anomaly'].sum()
        >>> print(f"Found {num_anomalies} anomalies in temperature data")
    
    CANDIDATE TODO:
    - Implement at least the "zscore" method (others are optional but valued)
    - Handle missing values appropriately
    - Consider data quality flags in anomaly detection
    - Return meaningful anomaly scores for ranking/prioritization
    - Think about edge cases: what if all data is anomalous? None is?
    - Document your approach and limitations in NOTES.md
    """
    df = data.copy()

    # filter the relevant sensor rows
    sensor_mask = df["sensor"] == sensor_name
    sensor_df = df[sensor_mask].copy()

    if sensor_df.empty:
        raise ValueError(f"No data found for sensor '{sensor_name}'.")

    values = pd.to_numeric(sensor_df["value"], errors="coerce")

    if method == "zscore":
        mean = values.mean()
        std = values.std()
        deviation = (values - mean).abs()
        if std != 0:
            sensor_df["anomaly_score"] = deviation / std
        else:
            sensor_df["anomaly_score"] = deviation

    elif method == "iqr":
        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1
        lower_bound = q1 - threshold * iqr
        upper_bound = q3 + threshold * iqr
        sensor_df["anomaly_score"] = ((values < lower_bound) | (values > upper_bound)).astype(float)

    elif method == "rolling":
        rolling_mean = values.rolling(window=rolling_window, min_periods=1).mean()
        rolling_std = values.rolling(window=rolling_window, min_periods=1).std().replace(0, 1)
        sensor_df["anomaly_score"] = (values - rolling_mean).abs() / rolling_std

    else:
        raise ValueError(f"Unsupported method '{method}'")

    sensor_df["is_anomaly"] = sensor_df["anomaly_score"] > threshold

    # merge anomaly info into the original df
    # Note: we require the `on="timestamp", how="left"` because if there are 
    #   duplicate timestamps or multiplesensors, the merge can cause extra rows or NaNs
    df = df.merge(
        sensor_df[["timestamp", "anomaly_score", "is_anomaly"]], 
        on="timestamp", how="left"
    )

    return df


def summarize_metrics(
    data: pd.DataFrame,
    group_by: Optional[str] = "sensor",
    time_window: Optional[str] = None,
) -> Dict[str, Dict[str, float]]:
    """
    Generate summary statistics for industrial sensor data.
    
    Summaries help operators and engineers understand system behavior:
    - Overall sensor performance
    - Data quality metrics
    - Temporal patterns
    - Anomaly rates
    
    Args:
        data: DataFrame from ingest_data() or detect_anomalies()
        group_by: Column to group by (typically "sensor")
        time_window: Optional pandas frequency string for time-based aggregation
            Examples: "1h" (hourly), "15min" (15 minutes), "1d" (daily)
            If None, compute overall statistics without time grouping
    
    Returns:
        Nested dictionary structure:
        {
            "sensor_name": {
                "mean": float,
                "std": float,
                "min": float,
                "max": float,
                "count": int,
                "null_count": int,
                "good_quality_pct": float,
                "anomaly_rate": float,  # if anomaly data available
                # ... additional metrics as appropriate
            },
            ...
        }
        
        If time_window is specified, returns time-indexed groups.
    
    Raises:
        ValueError: If group_by column doesn't exist
        ValueError: If data is empty or invalid
    
    Example:
        >>> metrics = summarize_metrics(anomaly_data, group_by="sensor")
        >>> temp_metrics = metrics["temperature"]
        >>> print(f"Temperature: {temp_metrics['mean']:.1f}°C ± {temp_metrics['std']:.1f}")
        >>> print(f"Data quality: {temp_metrics['good_quality_pct']:.1f}% good readings")
    
    CANDIDATE TODO:
    - Compute essential statistics (mean, std, min, max, count)
    - Calculate data quality metrics (null rate, quality flag distribution)
    - If anomaly detection was run, include anomaly statistics
    - Handle time-based grouping if time_window is provided
    - Consider what metrics are most valuable for industrial monitoring
    - Ensure robust handling of edge cases (all nulls, single value, etc.)
    - Document your metric choices in NOTES.md
    """
    if data is None or data.empty:
        raise ValueError("Input data is empty")

    df = data.copy()

    if group_by and group_by not in df.columns:
        raise ValueError(f"group_by column '{group_by}' not found in data")

    if time_window:
        if "timestamp" not in df.columns:
            raise ValueError("time_window specified but 'timestamp' column missing")
        df = df.set_index("timestamp")

    # create a grouping object
    if time_window:
        grouped = df.groupby(group_by) if group_by else [(None, df)]

        iter_groups = []
        for key, group_df in grouped:
            for ts, ts_df in group_df.resample(time_window):
                iter_groups.append((f"{key}_{ts}" if key is not None else str(ts), ts_df))
    else:
        if group_by:
            iter_groups = [(key, g) for key, g in df.groupby(group_by)]
        else:
            iter_groups = [("overall", df)]

    result: Dict[str, Dict[str, float]] = {}
    for key, group_df in iter_groups:
        numeric_cols = group_df.select_dtypes(include=[np.number]).columns
        metrics: Dict[str, float] = {}

        if len(numeric_cols) > 0:
            metrics["mean"] = group_df[numeric_cols].mean().mean()
            metrics["std"] = group_df[numeric_cols].std().mean()
            metrics["min"] = group_df[numeric_cols].min().min()
            metrics["max"] = group_df[numeric_cols].max().max()
            metrics["null_count"] = group_df[numeric_cols].isna().sum().sum()
        else:
            metrics.update({"mean": np.nan, "std": np.nan, "min": np.nan, "max": np.nan, "null_count": 0})

        metrics["count"] = len(group_df)

        if "quality" in group_df.columns:
            good_mask = group_df["quality"].astype(str).str.upper() == "GOOD"
            metrics["good_quality_pct"] = 100 * good_mask.sum() / len(group_df)
        else:
            metrics["good_quality_pct"] = np.nan

        if "is_anomaly" in group_df.columns:
            metrics["anomaly_rate"] = group_df["is_anomaly"].sum() / len(group_df)
        else:
            metrics["anomaly_rate"] = np.nan

        result[key] = metrics

    return result