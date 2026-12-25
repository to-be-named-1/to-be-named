maintenanceUnit = container "Maintenance unit" "Runs the platform's own jobs in the data plane, offered and leased like any unit; each job is a component." "Python" "Maintenance unit" {
    properties {
        "decisions" "D65"
    }

    probe = component "Probe" "Asks external sources for their current version or position and their contract when a run starts or a dataset is registered, checks and scans existing data at adoption, checks storage targets when they are registered, and observes external producers." "Python" {
        properties {
            "decisions" "D49, D51, D62, D63, D69, D70, D72, D74, D77, D79, D81, D94, D95, D96"
        }
    }
    projection = component "Projection" "Writes Iceberg metadata for every version of a managed tabular dataset that becomes current and registers it in a catalog, and writes a manifest of every managed dataset's current version beside its files." "Python, PyIceberg" {
        properties {
            "decisions" "D42, D44, D74, D76, D89"
        }
    }
    publication = component "Publication" "Commits versions made current by the platform to storage targets that have their own commit: Iceberg and Delta tables and Hive-style tables." "Python" {
        properties {
            "decisions" "D15, D55, D70"
        }
    }
    sampleBuilding = component "Sample building" "Builds and stores the samples that sample runs read." "Python, DuckDB" {
        properties {
            "decisions" "D50"
        }
    }
    commitRecovery = component "Commit recovery" "Completes an attempt whose container ended without its results acknowledged, by submitting what the attempt staged: its completion record, commit requests and checkpoint commits." "Python" {
        properties {
            "decisions" "D64, D65, D84"
        }
    }
    storageDeletion = component "Storage deletion" "Deletes the files that collection marking left unreferenced, with credentials scoped to them, and confirms each deletion." "Python" {
        properties {
            "decisions" "D64"
        }
    }
    integrityCheck = component "Integrity check" "Compares the files of chosen dataset versions with their manifests, by size and revision or by checksums, and reports files changed or deleted out of band." "Python" {
        properties {
            "decisions" "D64, D71, D81"
        }
    }
    restore = component "Restore" "Restores the altered files of a flagged version by copying, onto each file's key, the version of it that matches its manifest." "Python" {
        properties {
            "decisions" "D81"
        }
    }
    acceptance = component "Acceptance" "Copies the altered files of a flagged version into a new artifact, which becomes a new version of its dataset." "Python" {
        properties {
            "decisions" "D81"
        }
    }
    logReading = component "Log reading" "Reads the log chunks of a finished attempt from its staging, for pools whose storage browsers cannot reach." "Python" {
        properties {
            "decisions" "D65"
        }
    }
}
