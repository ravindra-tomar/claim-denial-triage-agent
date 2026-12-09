from datetime import timedelta


def business_deadline(start, days, holidays):

    while days > 0:

        start += timedelta(days=1)

        if start.weekday() < 5 and start not in holidays:
            days -= 1

    return start


def positive_days(value):

    days = int(value)

    if days <= 0 or days > 3660:
        raise ValueError("Invalid filing window")

    return days
