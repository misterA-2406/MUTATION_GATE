def moving_sum(xs, k):
    if k <= 0:
        raise ValueError('k must be positive')
    return [sum(xs[i:i+k]) for i in range(max(0, len(xs) - k + 1))]
