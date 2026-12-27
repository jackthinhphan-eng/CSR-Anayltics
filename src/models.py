# Class ServiceRequest (bước 4)
"""models.py - Modern Class for 311 Service Requests."""


class ServiceRequest:
    """A row in the CSV file, after being cleaned."""

    def __init__(self, unique_key, created, closed,
                 agency, complaint_type, status, borough):
        self.unique_key = unique_key          # string, example "60000001"
        self.created = created                # datetime or None
        self.closed = closed                  # datetime or None
        self.agency = agency                  # example "NYPD"
        self.complaint_type = complaint_type  # example "Noise - Residential"
        self.status = status                  # "Closed", "Open"... or "" if missing
        self.borough = borough                # example "BROOKLYN"

    @property
    def closure_hours(self):
        """Hours from creation to closure.

        Returns None if cannot calculate: missing one of the time markers,
        or closure date is earlier than creation date (incorrect data).
        """
        if self.created is None or self.closed is None:
            return None
        seconds = (self.closed - self.created).total_seconds()
        if seconds < 0:
            return None
        return seconds / 3600

    def __repr__(self):
        return (f"ServiceRequest({self.unique_key}, {self.agency}, "
                f"{self.complaint_type}, {self.status})")