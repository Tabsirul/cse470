
def availability_label(rooms_free: int, rooms_total: int) -> str:
    if rooms_total <= 0:
        return "No rooms to book"
    rooms_free = max(0, min(rooms_free, rooms_total))
    if rooms_free == 0:
        return f"Full (0 of {rooms_total} rooms free)"
    return f"{rooms_free} of {rooms_total} rooms free"