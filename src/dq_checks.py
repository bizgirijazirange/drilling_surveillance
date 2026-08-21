# ============================================================
# dq_checks.py
# ============================================================

from pyspark.sql import functions as F

from config_loader import config


# ============================================================
# HELPER
# ============================================================

def get_percentage(bad_count, total_count):

    if total_count == 0:
        return 0

    return (bad_count / total_count) * 100


# ============================================================
# 1. NULL / NA / EMPTY CHECK
# ============================================================

def check_null_na_empty(df):

    total_rows = df.count()

    results = {}

    for field in df.schema.fields:

        column = field.name

        # ----------------------------------------------------
        # NULL
        # ----------------------------------------------------

        null_count = df.filter(
            F.col(column).isNull()
        ).count()

        na_count = 0
        empty_count = 0

        # ----------------------------------------------------
        # STRING VALUES
        # ----------------------------------------------------

        if field.dataType.simpleString() == "string":

            na_count = df.filter(

                F.upper(
                    F.trim(
                        F.col(column)
                    )
                ).isin(
                    "NA",
                    "N/A"
                )

            ).count()

            empty_count = df.filter(

                F.trim(
                    F.col(column)
                ) == ""

            ).count()

        # ----------------------------------------------------
        # TOTAL
        # ----------------------------------------------------

        total_bad = (
            null_count
            + na_count
            + empty_count
        )

        bad_percentage = get_percentage(
            total_bad,
            total_rows
        )

        threshold = (
            config.NULL_THRESHOLD_PERCENT
        )

        status = (
            "PASS"
            if bad_percentage <= threshold
            else "FAIL"
        )

        results[column] = {

            "null_count": null_count,

            "na_count": na_count,

            "empty_count": empty_count,

            "bad_count": total_bad,

            "bad_percentage": bad_percentage,

            "threshold": threshold,

            "status": status

        }

    return results


# ============================================================
# 2. DUPLICATE CHECK
# ============================================================

def check_duplicate_hashes(df):

    total_rows = df.count()

    hash_column = config.RECORD_HASH_COLUMN

    duplicate_groups = (

        df.groupBy(hash_column)

        .count()

        .filter(
            F.col("count") > 1
        )

    )

    duplicate_hash_groups = (
        duplicate_groups.count()
    )

    duplicate_records = (

        duplicate_groups

        .select(

            F.sum(
                F.col("count") - 1
            ).alias(
                "duplicate_records"
            )

        )

        .collect()[0]["duplicate_records"]

    )

    if duplicate_records is None:

        duplicate_records = 0

    duplicate_percentage = get_percentage(
        duplicate_records,
        total_rows
    )

    threshold = (
        config.DUPLICATE_THRESHOLD_PERCENT
    )

    status = (
        "PASS"
        if duplicate_percentage <= threshold
        else "FAIL"
    )

    return {

        "duplicate_hash_groups":
            duplicate_hash_groups,

        "duplicate_records":
            int(duplicate_records),

        "duplicate_percentage":
            duplicate_percentage,

        "threshold":
            threshold,

        "status":
            status
    }


# ============================================================
# 3. PARSE EVENT TIME
# ============================================================

def parse_event_time(df):

    column = config.EVENT_TIME_COLUMN

    parsed_time = F.coalesce(

        # yyyy-MM-dd HH:mm:ss
        F.try_to_timestamp(

            F.col(column),

            F.lit(
                "yyyy-MM-dd HH:mm:ss"
            )

        ),

        # ISO UTC
        F.try_to_timestamp(

            F.col(column),

            F.lit(
                "yyyy-MM-dd'T'HH:mm:ss'Z'"
            )

        ),

        # dd/MM/yyyy HH:mm:ss
        F.try_to_timestamp(

            F.col(column),

            F.lit(
                "dd/MM/yyyy HH:mm:ss"
            )

        ),

        # MM/dd/yyyy HH:mm:ss
        F.try_to_timestamp(

            F.col(column),

            F.lit(
                "MM/dd/yyyy HH:mm:ss"
            )

        )

    )

    return df.withColumn(
        "event_timestamp",
        parsed_time
    )


# ============================================================
# 4. TIMESTAMP VALIDITY
# ============================================================

def check_timestamp_validity(df):

    df = parse_event_time(df)

    total_rows = df.count()

    invalid_count = (

        df.filter(
            F.col("event_timestamp").isNull()
            &
            F.col(config.EVENT_TIME_COLUMN).isNotNull()
        )

        .count()

    )

    invalid_percentage = get_percentage(
        invalid_count,
        total_rows
    )

    threshold = (
        config.INVALID_TIMESTAMP_THRESHOLD_PERCENT
    )

    status = (
        "PASS"
        if invalid_percentage <= threshold
        else "FAIL"
    )

    return {

        "total_records":
            total_rows,

        "invalid_records":
            invalid_count,

        "invalid_percentage":
            invalid_percentage,

        "threshold":
            threshold,

        "status":
            status,

        "df":
            df
    }


# ============================================================
# 5. RECORDS PER MINUTE
# ============================================================

def check_records_per_minute(df):

    df = parse_event_time(df)

    records_per_minute = (

        df.filter(
            F.col("event_timestamp").isNotNull()
        )

        .withColumn(

            "event_minute",

            F.date_trunc(
                "minute",
                F.col("event_timestamp")
            )

        )

        .groupBy(
            "event_minute"
        )

        .count()

        .withColumnRenamed(
            "count",
            "records_per_minute"
        )

    )

    expected = (
        config.EXPECTED_RECORDS_PER_MINUTE
    )

    incorrect_minutes = (

        records_per_minute

        .filter(

            F.col("records_per_minute")
            != expected

        )

    )

    total_minutes = (
        records_per_minute.count()
    )

    incorrect_count = (
        incorrect_minutes.count()
    )

    incorrect_percentage = get_percentage(
        incorrect_count,
        total_minutes
    )

    threshold = (
        config.RECORDS_PER_MINUTE_THRESHOLD_PERCENT
    )

    status = (
        "PASS"
        if incorrect_percentage <= threshold
        else "FAIL"
    )

    return {

        "records_per_minute":
            records_per_minute,

        "total_minutes":
            total_minutes,

        "incorrect_minutes":
            incorrect_count,

        "incorrect_percentage":
            incorrect_percentage,

        "threshold":
            threshold,

        "status":
            status
    }


# ============================================================
# 6. LATE ARRIVING DATA
# ============================================================

def check_late_records(df):

    if "event_timestamp" not in df.columns:

        df = parse_event_time(df)

    df = df.withColumn(

        "arrival_delay_hours",

        (

            F.unix_timestamp(
                F.col(
                    config.INGEST_TIME_COLUMN
                )
            )

            -

            F.unix_timestamp(
                F.col("event_timestamp")
            )

        ) / 3600

    )

    late_records = (

        df.filter(

            F.col("arrival_delay_hours")
            >= config.LATE_THRESHOLD_HOURS

        )

    )

    total_rows = df.count()

    late_count = (
        late_records.count()
    )

    late_percentage = get_percentage(
        late_count,
        total_rows
    )

    threshold = (
        config.LATE_RECORD_THRESHOLD_PERCENT
    )

    status = (
        "PASS"
        if late_percentage <= threshold
        else "FAIL"
    )

    return {

        "late_records":
            late_count,

        "late_percentage":
            late_percentage,

        "threshold":
            threshold,

        "status":
            status,

        "late_record_df":
            late_records
    }



# ============================================================
# 9. SENTINEL VALUE CHECK
# ============================================================

def check_sentinel_values(df):

    total_rows = df.count()

    results = {}

    for column, sentinel in (
        config.SENTINEL_VALUES.items()
    ):

        if column not in df.columns:
            continue

        sentinel_count = (

            df.filter(
                F.col(column) == sentinel
            )

            .count()

        )

        percentage = get_percentage(
            sentinel_count,
            total_rows
        )

        threshold = (
            config.SENTINEL_THRESHOLD_PERCENT
        )

        status = (
            "PASS"
            if percentage <= threshold
            else "FAIL"
        )

        results[column] = {

            "sentinel":
                sentinel,

            "count":
                sentinel_count,

            "percentage":
                percentage,

            "threshold":
                threshold,

            "status":
                status

        }

    return results


# ============================================================
# 11. RESCUED DATA CHECK
# ============================================================

def check_rescued_data(df):

    total_rows = df.count()

    rescued_count = (

        df.filter(

            F.col("_rescued_data").isNotNull()

            &

            (
                F.trim(
                    F.col("_rescued_data")
                ) != ""
            )

        )

        .count()

    )

    percentage = get_percentage(
        rescued_count,
        total_rows
    )

    threshold = (
        config.RESCUED_DATA_THRESHOLD_PERCENT
    )

    status = (
        "PASS"
        if percentage <= threshold
        else "FAIL"
    )

    return {

        "rescued_records":
            rescued_count,

        "rescued_percentage":
            percentage,

        "threshold":
            threshold,

        "status":
            status
    }


# ============================================================
# 12. RUN ALL CHECKS
# ============================================================

def run_dq_checks(df):

    results = {}

    results["null_check"] = (
        check_null_na_empty(df)
    )

    results["duplicate_check"] = (
        check_duplicate_hashes(df)
    )

    results["timestamp_check"] = (
        check_timestamp_validity(df)
    )

    results["records_per_minute"] = (
        check_records_per_minute(df)
    )

    timestamp_df = (
        results["timestamp_check"]["df"]
    )

    results["late_records"] = (
        check_late_records(
            timestamp_df
        )
    )

    results["sentinel_values"] = (
        check_sentinel_values(df)
    )

    results["rescued_data"] = (
        check_rescued_data(df)
    )

    return results