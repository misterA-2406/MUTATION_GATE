def is_valid_port(port):
    return isinstance(port, int) and not isinstance(port, bool) and 1 <= port <= 65535

def parse_host_port(spec):
    host, port = spec.rsplit(':', 1)
    return host.strip(), int(port)
