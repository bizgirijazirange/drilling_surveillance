# ============================================================
# test_dq_checks.py
# Unit tests for drilling surveillance data quality checks
# ============================================================

import pytest
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, IntegerType
from datetime import datetime, timedelta

import dq_checks
import config


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture(scope="module")
def spark():
    """
    Create a Spark session for testing.
    Uses existing session if available (typical in Databricks).
    """
    return SparkSession.builder.getOrCreate()


@pytest.fixture
def sample_df_with_nulls(spark):
    """
    Sample DataFrame with NULL, NA, N/A, and empty values.
    """
    data = [
        ("A", "valid", "data1"),
        ("B", None, "data2"),       # NULL
        ("C", "NA", "data3"),        # NA
        ("D", "N/A", "data4"),       # N/A
        ("E", "", "data5"),          # Empty
        ("F", "  ", "data6"),        # Whitespace (should be treated as empty)
        ("G", "valid", None),
    ]
    
    schema = StructType([
        StructField("id", StringType(), True),
        StructField("status", StringType(), True),
        StructField("value", StringType(), True)
    ])
    
    return spark.createDataFrame(data, schema)


@pytest.fixture
def sample_df_with_duplicates(spark):
    """
    Sample DataFrame with duplicate _record_hash values.
    """
    data = [
        ("hash1", "record1"),
        ("hash2", "record2"),
        ("hash1", "record3"),  # Duplicate of hash1
        ("hash3", "record4"),
        ("hash1", "record5"),  # Another duplicate of hash1
        ("hash2", "record6"),  # Duplicate of hash2
    ]
    
    schema = StructType([
        StructField("_record_hash", StringType(), True),
        StructField("data", StringType(), True)
    ])
    
    return spark.createDataFrame(data, schema)


@pytest.fixture
def sample_df_with_timestamps(spark):
    """
    Sample DataFrame with various timestamp formats.
    """
    data = [
        ("2024-01-15 10:30:00",),     # Standard format
        ("2024-01-15T10:31:00Z",),     # ISO UTC format
        ("15/01/2024 10:32:00",),      # DD/MM/YYYY
        ("01/15/2024 10:33:00",),      # MM/DD/YYYY
        ("invalid_timestamp",),         # Invalid
    ]
    
    schema = StructType([
        StructField("event_time", StringType(), True)
    ])
    
    return spark.createDataFrame(data, schema)


@pytest.fixture
def sample_df_with_event_times(spark):
    """
    Sample DataFrame with event_time for records per minute check.
    """
    base_time = datetime(2024, 1, 15, 10, 0, 0)
    
    data = []
    # Minute 1: 6 records (expected)
    for i in range(6):
        data.append((str(base_time + timedelta(seconds=i*10)),))
    
    # Minute 2: 5 records (below expected)
    for i in range(5):
        data.append((str(base_time + timedelta(minutes=1, seconds=i*10)),))
    
    # Minute 3: 7 records (above expected)
    for i in range(7):
        data.append((str(base_time + timedelta(minutes=2, seconds=i*8)),))
    
    schema = StructType([
        StructField("event_time", StringType(), True)
    ])
    
    return spark.createDataFrame(data, schema)


@pytest.fixture
def sample_df_with_late_arrivals(spark):
    """
    Sample DataFrame with late arriving records.
    """
    event_base = datetime(2024, 1, 10, 10, 0, 0)
    
    data = [
        # On-time records (< 72 hours delay)
        (str(event_base), str(event_base + timedelta(hours=24))),
        (str(event_base), str(event_base + timedelta(hours=48))),
        
        # Late records (>= 72 hours delay)
        (str(event_base), str(event_base + timedelta(hours=72))),
        (str(event_base), str(event_base + timedelta(hours=96))),
    ]
    
    schema = StructType([
        StructField("event_time", StringType(), True),
        StructField("_ingest_timestamp", StringType(), True)
    ])
    
    return spark.createDataFrame(data, schema)


@pytest.fixture
def sample_df_with_sentinel_values(spark):
    """
    Sample DataFrame with sentinel values for specific columns.
    """
    data = [
        (100.0, 50),
        (200.0, 100),
        (-999.25, 9999),  # Both sentinel values
        (150.0, 75),
        (-999.25, 80),    # Only standpipe_pressure is sentinel
        (180.0, 9999),    # Only surface_rpm is sentinel
    ]
    
    schema = StructType([
        StructField("standpipe_pressure_psi", DoubleType(), True),
        StructField("surface_rpm", IntegerType(), True)
    ])
    
    return spark.createDataFrame(data, schema)


@pytest.fixture
def sample_df_with_rescued_data(spark):
    """
    Sample DataFrame with _rescued_data column.
    """
    data = [
        ("record1", None),
        ("record2", ""),
        ("record3", "some rescued data"),
        ("record4", None),
        ("record5", "more rescued data"),
    ]
    
    schema = StructType([
        StructField("data", StringType(), True),
        StructField("_rescued_data", StringType(), True)
    ])
    
    return spark.createDataFrame(data, schema)


# ============================================================
# TEST: get_percentage
# ============================================================

def test_get_percentage_calculates_correctly():
    """
    Verifies that get_percentage helper function works correctly.
    """
    assert dq_checks.get_percentage(5, 10) == 50.0
    assert dq_checks.get_percentage(1, 4) == 25.0
    assert dq_checks.get_percentage(0, 10) == 0.0
    assert dq_checks.get_percentage(0, 0) == 0.0  # Edge case: empty dataframe


# ============================================================
# TEST: check_null_na_empty
# ============================================================

def test_check_null_na_empty_detects_nulls(sample_df_with_nulls):
    """
    Verifies that check_null_na_empty correctly identifies NULL values.
    """
    results = dq_checks.check_null_na_empty(sample_df_with_nulls)
    
    # Check that status column has 1 NULL
    assert results["status"]["null_count"] == 1
    
    # Check that value column has 1 NULL
    assert results["value"]["null_count"] == 1


def test_check_null_na_empty_detects_na_values(sample_df_with_nulls):
    """
    Verifies that check_null_na_empty correctly identifies NA and N/A values.
    """
    results = dq_checks.check_null_na_empty(sample_df_with_nulls)
    
    # Check that status column has 2 NA values ("NA" and "N/A")
    assert results["status"]["na_count"] == 2


def test_check_null_na_empty_detects_empty_strings(sample_df_with_nulls):
    """
    Verifies that check_null_na_empty correctly identifies empty strings.
    """
    results = dq_checks.check_null_na_empty(sample_df_with_nulls)
    
    # Check that status column has 2 empty values ("" and "  ")
    assert results["status"]["empty_count"] == 2


def test_check_null_na_empty_calculates_total_bad(sample_df_with_nulls):
    """
    Verifies that total bad values are calculated correctly.
    """
    results = dq_checks.check_null_na_empty(sample_df_with_nulls)
    
    # Status column: 1 NULL + 2 NA + 2 EMPTY = 5 total bad
    assert results["status"]["bad_count"] == 5


def test_check_null_na_empty_calculates_percentage(sample_df_with_nulls):
    """
    Verifies that bad percentage is calculated correctly.
    """
    results = dq_checks.check_null_na_empty(sample_df_with_nulls)
    total_rows = 7
    
    # Status column: 5 bad out of 7 = 71.43%
    expected_percentage = (5 / total_rows) * 100
    assert abs(results["status"]["bad_percentage"] - expected_percentage) < 0.01


def test_check_null_na_empty_pass_fail_status(sample_df_with_nulls):
    """
    Verifies that PASS/FAIL status is assigned correctly based on threshold.
    """
    results = dq_checks.check_null_na_empty(sample_df_with_nulls)
    
    # Status column has >0.5% bad values, should FAIL
    assert results["status"]["status"] == "FAIL"
    
    # ID column has no bad values, should PASS
    assert results["id"]["status"] == "PASS"


def test_check_null_na_empty_handles_empty_dataframe(spark):
    """
    Verifies that the function handles empty DataFrames without errors.
    """
    empty_df = spark.createDataFrame([], StructType([
        StructField("col1", StringType(), True)
    ]))
    
    results = dq_checks.check_null_na_empty(empty_df)
    
    assert results["col1"]["bad_percentage"] == 0
    assert results["col1"]["status"] == "PASS"


# ============================================================
# TEST: check_duplicate_hashes
# ============================================================

def test_check_duplicate_hashes_counts_duplicate_groups(sample_df_with_duplicates):
    """
    Verifies that duplicate hash groups are counted correctly.
    """
    results = dq_checks.check_duplicate_hashes(sample_df_with_duplicates)
    
    # hash1 and hash2 appear multiple times = 2 duplicate groups
    assert results["duplicate_hash_groups"] == 2


def test_check_duplicate_hashes_counts_duplicate_records(sample_df_with_duplicates):
    """
    Verifies that duplicate records are counted correctly.
    (count - 1 for each duplicate group)
    """
    results = dq_checks.check_duplicate_hashes(sample_df_with_duplicates)
    
    # hash1: 3 occurrences = 2 duplicates
    # hash2: 2 occurrences = 1 duplicate
    # Total: 3 duplicate records
    assert results["duplicate_records"] == 3


def test_check_duplicate_hashes_calculates_percentage(sample_df_with_duplicates):
    """
    Verifies that duplicate percentage is calculated correctly.
    """
    results = dq_checks.check_duplicate_hashes(sample_df_with_duplicates)
    
    # 3 duplicates out of 6 total = 50%
    expected_percentage = (3 / 6) * 100
    assert abs(results["duplicate_percentage"] - expected_percentage) < 0.01


def test_check_duplicate_hashes_pass_fail_status(sample_df_with_duplicates):
    """
    Verifies that PASS/FAIL status is assigned correctly.
    """
    results = dq_checks.check_duplicate_hashes(sample_df_with_duplicates)
    
    # 50% duplicates > 0.5% threshold, should FAIL
    assert results["status"] == "FAIL"


def test_check_duplicate_hashes_handles_no_duplicates(spark):
    """
    Verifies that the function handles DataFrames with no duplicates.
    """
    data = [
        ("hash1", "record1"),
        ("hash2", "record2"),
        ("hash3", "record3"),
    ]
    
    schema = StructType([
        StructField("_record_hash", StringType(), True),
        StructField("data", StringType(), True)
    ])
    
    df = spark.createDataFrame(data, schema)
    results = dq_checks.check_duplicate_hashes(df)
    
    assert results["duplicate_records"] == 0
    assert results["duplicate_percentage"] == 0
    assert results["status"] == "PASS"


# ============================================================
# TEST: parse_event_time
# ============================================================

def test_parse_event_time_standard_format(sample_df_with_timestamps):
    """
    Verifies that standard format (yyyy-MM-dd HH:mm:ss) is parsed correctly.
    """
    result_df = dq_checks.parse_event_time(sample_df_with_timestamps)
    
    # Check that event_timestamp column is added
    assert "event_timestamp" in result_df.columns
    
    # Check that at least one timestamp was parsed
    non_null_count = result_df.filter(
        F.col("event_timestamp").isNotNull()
    ).count()
    
    assert non_null_count >= 4  # At least 4 valid formats


def test_parse_event_time_handles_multiple_formats(sample_df_with_timestamps):
    """
    Verifies that multiple timestamp formats are parsed correctly.
    """
    result_df = dq_checks.parse_event_time(sample_df_with_timestamps)
    
    rows = result_df.collect()
    
    # First 4 rows should have valid timestamps
    assert rows[0]["event_timestamp"] is not None
    assert rows[1]["event_timestamp"] is not None
    assert rows[2]["event_timestamp"] is not None
    assert rows[3]["event_timestamp"] is not None
    
    # Last row (invalid) should be NULL
    assert rows[4]["event_timestamp"] is None


# ============================================================
# TEST: check_records_per_minute
# ============================================================

def test_check_records_per_minute_identifies_incorrect(sample_df_with_event_times):
    """
    Verifies that minutes with incorrect record counts are identified.
    """
    results = dq_checks.check_records_per_minute(sample_df_with_event_times)
    
    # Expected: 6 records per minute
    # Minute 1: 6 (correct)
    # Minute 2: 5 (incorrect)
    # Minute 3: 7 (incorrect)
    
    assert results["total_minutes"] == 3
    assert results["incorrect_minutes"] == 2


def test_check_records_per_minute_calculates_percentage(sample_df_with_event_times):
    """
    Verifies that incorrect percentage is calculated correctly.
    """
    results = dq_checks.check_records_per_minute(sample_df_with_event_times)
    
    # 2 incorrect out of 3 total = 66.67%
    expected_percentage = (2 / 3) * 100
    assert abs(results["incorrect_percentage"] - expected_percentage) < 0.01


def test_check_records_per_minute_pass_fail_status(sample_df_with_event_times):
    """
    Verifies that PASS/FAIL status is assigned correctly.
    """
    results = dq_checks.check_records_per_minute(sample_df_with_event_times)
    
    # 66.67% incorrect > 0.5% threshold, should FAIL
    assert results["status"] == "FAIL"


# ============================================================
# TEST: check_late_records
# ============================================================

def test_check_late_records_identifies_late_arrivals(sample_df_with_late_arrivals):
    """
    Verifies that late arriving records are identified correctly.
    """
    results = dq_checks.check_late_records(sample_df_with_late_arrivals)
    
    # 2 records are >= 72 hours late
    assert results["late_records"] == 2


def test_check_late_records_calculates_percentage(sample_df_with_late_arrivals):
    """
    Verifies that late percentage is calculated correctly.
    """
    results = dq_checks.check_late_records(sample_df_with_late_arrivals)
    
    # 2 late out of 4 total = 50%
    expected_percentage = (2 / 4) * 100
    assert abs(results["late_percentage"] - expected_percentage) < 0.01


def test_check_late_records_pass_fail_status(sample_df_with_late_arrivals):
    """
    Verifies that PASS/FAIL status is assigned correctly.
    """
    results = dq_checks.check_late_records(sample_df_with_late_arrivals)
    
    # 50% late equals threshold (0.5%), should PASS
    assert results["status"] == "PASS"


# ============================================================
# TEST: check_timestamp_validity
# ============================================================

def test_check_timestamp_validity_identifies_invalid(sample_df_with_timestamps):
    """
    Verifies that invalid timestamps are identified correctly.
    """
    results = dq_checks.check_timestamp_validity(sample_df_with_timestamps)
    
    # 1 record has invalid timestamp
    assert results["invalid_records"] == 1


def test_check_timestamp_validity_calculates_percentage(sample_df_with_timestamps):
    """
    Verifies that invalid percentage is calculated correctly.
    """
    results = dq_checks.check_timestamp_validity(sample_df_with_timestamps)
    
    # 1 invalid out of 5 total = 20%
    expected_percentage = (1 / 5) * 100
    assert abs(results["invalid_percentage"] - expected_percentage) < 0.01


def test_check_timestamp_validity_returns_dataframe(sample_df_with_timestamps):
    """
    Verifies that the function returns the DataFrame with parsed timestamps.
    """
    results = dq_checks.check_timestamp_validity(sample_df_with_timestamps)
    
    assert "df" in results
    assert "event_timestamp" in results["df"].columns


# ============================================================
# TEST: check_sentinel_values
# ============================================================

def test_check_sentinel_values_identifies_sentinels(sample_df_with_sentinel_values):
    """
    Verifies that sentinel values are identified correctly.
    """
    results = dq_checks.check_sentinel_values(sample_df_with_sentinel_values)
    
    # standpipe_pressure_psi: -999.25 appears 2 times
    assert results["standpipe_pressure_psi"]["count"] == 2
    
    # surface_rpm: 9999 appears 2 times
    assert results["surface_rpm"]["count"] == 2


def test_check_sentinel_values_calculates_percentage(sample_df_with_sentinel_values):
    """
    Verifies that sentinel percentage is calculated correctly.
    """
    results = dq_checks.check_sentinel_values(sample_df_with_sentinel_values)
    
    # 2 out of 6 total = 33.33%
    expected_percentage = (2 / 6) * 100
    assert abs(results["standpipe_pressure_psi"]["percentage"] - expected_percentage) < 0.01


def test_check_sentinel_values_includes_sentinel_value(sample_df_with_sentinel_values):
    """
    Verifies that the sentinel value itself is included in results.
    """
    results = dq_checks.check_sentinel_values(sample_df_with_sentinel_values)
    
    assert results["standpipe_pressure_psi"]["sentinel"] == -999.25
    assert results["surface_rpm"]["sentinel"] == 9999


def test_check_sentinel_values_handles_missing_columns(spark):
    """
    Verifies that the function skips columns that don't exist in the DataFrame.
    """
    data = [(100.0,), (200.0,)]
    schema = StructType([StructField("other_column", DoubleType(), True)])
    df = spark.createDataFrame(data, schema)
    
    results = dq_checks.check_sentinel_values(df)
    
    # Should not have results for columns not in DataFrame
    assert "standpipe_pressure_psi" not in results
    assert "surface_rpm" not in results


# ============================================================
# TEST: check_rescued_data
# ============================================================

def test_check_rescued_data_counts_rescued(sample_df_with_rescued_data):
    """
    Verifies that rescued data records are counted correctly.
    """
    results = dq_checks.check_rescued_data(sample_df_with_rescued_data)
    
    # 2 records have non-null, non-empty _rescued_data
    assert results["rescued_records"] == 2


def test_check_rescued_data_calculates_percentage(sample_df_with_rescued_data):
    """
    Verifies that rescued percentage is calculated correctly.
    """
    results = dq_checks.check_rescued_data(sample_df_with_rescued_data)
    
    # 2 out of 5 total = 40%
    expected_percentage = (2 / 5) * 100
    assert abs(results["rescued_percentage"] - expected_percentage) < 0.01


def test_check_rescued_data_ignores_empty_strings(sample_df_with_rescued_data):
    """
    Verifies that empty strings are not counted as rescued data.
    """
    results = dq_checks.check_rescued_data(sample_df_with_rescued_data)
    
    # Only 2 non-empty rescued data records
    assert results["rescued_records"] == 2


# ============================================================
# TEST: run_dq_checks
# ============================================================

def test_run_dq_checks_returns_all_results(spark):
    """
    Verifies that run_dq_checks executes all checks and returns results.
    """
    # Create a more complete DataFrame for integration test
    base_time = datetime(2024, 1, 15, 10, 0, 0)
    
    data = []
    for i in range(6):
        data.append(
            (
                f"hash{i}",
                str(base_time + timedelta(seconds=i*10)),
                str(base_time + timedelta(hours=24)),
                "valid",
                100.0,
                50,
                None
            )
        )
    
    schema = StructType([
        StructField("_record_hash", StringType(), True),
        StructField("event_time", StringType(), True),
        StructField("_ingest_timestamp", StringType(), True),
        StructField("status", StringType(), True),
        StructField("standpipe_pressure_psi", DoubleType(), True),
        StructField("surface_rpm", IntegerType(), True),
        StructField("_rescued_data", StringType(), True)
    ])
    
    df = spark.createDataFrame(data, schema)
    
    results = dq_checks.run_dq_checks(df)
    
    # Check that all result keys are present
    assert "null_check" in results
    assert "duplicate_check" in results
    assert "timestamp_check" in results
    assert "records_per_minute" in results
    assert "late_records" in results
    assert "sentinel_values" in results
    assert "rescued_data" in results


def test_run_dq_checks_null_results_structure(spark):
    """
    Verifies that null_check has the expected structure.
    """
    base_time = datetime(2024, 1, 15, 10, 0, 0)
    
    data = []
    for i in range(6):
        data.append(
            (
                f"hash{i}",
                str(base_time + timedelta(seconds=i*10)),
                str(base_time + timedelta(hours=24)),
                "valid",
                100.0,
                50,
                None
            )
        )
    
    schema = StructType([
        StructField("_record_hash", StringType(), True),
        StructField("event_time", StringType(), True),
        StructField("_ingest_timestamp", StringType(), True),
        StructField("status", StringType(), True),
        StructField("standpipe_pressure_psi", DoubleType(), True),
        StructField("surface_rpm", IntegerType(), True),
        StructField("_rescued_data", StringType(), True)
    ])
    
    df = spark.createDataFrame(data, schema)
    results = dq_checks.run_dq_checks(df)
    
    null_check = results["null_check"]
    
    # Check structure for at least one column
    first_col = list(null_check.keys())[0]
    assert "null_count" in null_check[first_col]
    assert "na_count" in null_check[first_col]
    assert "empty_count" in null_check[first_col]
    assert "bad_count" in null_check[first_col]
    assert "bad_percentage" in null_check[first_col]
    assert "threshold" in null_check[first_col]
    assert "status" in null_check[first_col]


# ============================================================
# TEST: Integration Tests
# ============================================================

def test_integration_all_checks_pass(spark):
    """
    Integration test verifying all checks work together on clean data.
    """
    base_time = datetime(2024, 1, 15, 10, 0, 0)
    
    # Create clean data: 6 records per minute for 3 minutes
    data = []
    for minute in range(3):
        for record in range(6):
            data.append(
                (
                    f"hash_{minute}_{record}",  # Unique hashes
                    str(base_time + timedelta(minutes=minute, seconds=record*10)),
                    str(base_time + timedelta(minutes=minute, seconds=record*10, hours=1)),
                    "valid",
                    100.0 + record,  # No sentinel values
                    50 + record,     # No sentinel values
                    None             # No rescued data
                )
            )
    
    schema = StructType([
        StructField("_record_hash", StringType(), True),
        StructField("event_time", StringType(), True),
        StructField("_ingest_timestamp", StringType(), True),
        StructField("status", StringType(), True),
        StructField("standpipe_pressure_psi", DoubleType(), True),
        StructField("surface_rpm", IntegerType(), True),
        StructField("_rescued_data", StringType(), True)
    ])
    
    df = spark.createDataFrame(data, schema)
    results = dq_checks.run_dq_checks(df)
    
    # All checks should pass for clean data
    assert results["duplicate_check"]["status"] == "PASS"
    assert results["timestamp_check"]["status"] == "PASS"
    assert results["records_per_minute"]["status"] == "PASS"
    assert results["late_records"]["status"] == "PASS"
    assert results["rescued_data"]["status"] == "PASS"
    
    # All null checks should pass
    for col_result in results["null_check"].values():
        assert col_result["status"] == "PASS"
    
    # All sentinel checks should pass
    for col_result in results["sentinel_values"].values():
        assert col_result["status"] == "PASS"