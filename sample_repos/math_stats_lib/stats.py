def mean(xs):
    if not xs:
        return 0.0
    return sum(xs) / len(xs)

def clamp(val, lo, hi):
    if val < lo:
        return lo
    if val > hi:
        return hi
    return val
