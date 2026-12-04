def to_snake(name):
    out = []
    for ch in name:
        if ch.isupper() and out:
            out.append('_')
        out.append(ch.lower())
    return ''.join(out)
