from sqlalchemy import text

def record_run(conn, dataset_name, source_name, received, accepted, rejected, status, details=""):
    conn.execute(text("""
        INSERT INTO audit.ingestion_runs
        (dataset_name, source_name, completed_at, records_received,
         records_accepted, records_rejected, status, details)
        VALUES (:dataset, :source, now(), :received, :accepted, :rejected, :status, :details)
    """), {
        "dataset": dataset_name, "source": source_name,
        "received": received, "accepted": accepted, "rejected": rejected,
        "status": status, "details": details
    })
