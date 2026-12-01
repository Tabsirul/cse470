from pydantic import BaseModel


class Totals(BaseModel):
    bookings: int  # active bookings (not cancelled)
    completed_sessions: int
    money_paid: int  # taka students paid (held + released)
    paid_to_tutors: int  # taka already released to tutors


class ChartBar(BaseModel):
    label: str  # e.g. "CSE470", "9 AM - 10 AM" or "2026-11"
    count: int  # number of bookings


class TutorEarning(BaseModel):
    tutor_id: int
    tutor_name: str
    released: int  # taka already paid to the tutor
    pending: int  # taka the tutor will get when held sessions are done
    total: int


class AnalyticsReport(BaseModel):
    totals: Totals
    subject_demand: list[ChartBar]  # bookings per course
    peak_hours: list[ChartBar]  # bookings per hour of the day
    monthly_trend: list[ChartBar]  # bookings per month
    tutor_earnings: list[TutorEarning]
