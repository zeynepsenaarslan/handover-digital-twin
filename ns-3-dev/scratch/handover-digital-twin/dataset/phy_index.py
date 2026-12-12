"""Disk-backed exact measurement index for large validation runs."""

import sqlite3


class DiskMeasurements:
    """Compact exact PHY index for long traces that exceed available RAM."""

    def __init__(self, connection):
        self.connection = connection
        self.count = 0
        connection.execute("PRAGMA journal_mode=OFF")
        connection.execute("PRAGMA synchronous=OFF")
        connection.execute(
            "CREATE TABLE phy (imsi INTEGER, cell INTEGER, bwp INTEGER, t INTEGER, "
            "rsrp TEXT, rsrq TEXT, serving TEXT, PRIMARY KEY (t, imsi, cell, bwp)) WITHOUT ROWID")

    def add(self, key, row):
        imsi, cell, bwp, timestamp = key
        try:
            self.connection.execute("INSERT INTO phy VALUES (?,?,?,?,?,?,?)",
                                    (imsi, cell, bwp, timestamp, row["rsrp_dbm"],
                                     row["rsrq_db"], row["serving_cell"]))
        except sqlite3.IntegrityError as error:
            raise ValueError(f"Duplicate PHY measurement: {key}") from error
        self.count += 1

    def get(self, key):
        imsi, cell, bwp, timestamp = key
        row = self.connection.execute(
            "SELECT rsrp,rsrq,serving FROM phy WHERE t=? AND imsi=? AND cell=? AND bwp=?",
            (timestamp, imsi, cell, bwp)).fetchone()
        return dict(zip(("rsrp_dbm", "rsrq_db", "serving_cell"), row)) if row else None

    def __len__(self):
        return self.count
