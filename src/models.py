"""models.py - Model class for NYC 311 Service Requests."""
from datetime import datetime


class ServiceRequest:
    """A row in the CSV file, after being cleaned."""

    __slots__ = (
        "unique_key",
        "created",
        "closed",
        "agency",
        "complaint_type",
        "status",
        "borough",
    )

    def __init__(
        self,
        unique_key: str,
        created: datetime | None,
        closed: datetime | None,
        agency: str,
        complaint_type: str,
        status: str,
        borough: str,
    ):
        self.unique_key = unique_key
        self.created = created
        self.closed = closed
        self.agency = agency
        self.complaint_type = complaint_type
        self.status = status
        self.borough = borough

    @property
    def closure_hours(self) -> float | None:
        """Hours from creation to closure.

        Returns None if missing a timestamp or closure is earlier than creation.
        """
        if self.created is None or self.closed is None:
            return None
        seconds = (self.closed - self.created).total_seconds()
        if seconds < 0:
            return None
        return seconds / 3600

    def __repr__(self) -> str:
        return (
            f"ServiceRequest({self.unique_key!r}, {self.agency!r}, "
            f"{self.complaint_type!r}, {self.status!r})"
        )