def require_keys(data, keys):
    missing = [k for k in keys if k not in data]
    if missing:
        raise ValueError(f'Missing keys: {missing}')
    return True
