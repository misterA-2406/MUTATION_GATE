import pytest
import click
from click.testing import CliRunner


def test_bytesize_si_and_iec_units():
    bs = click.ByteSize()
    assert bs.name == "bytesize"
    assert bs.convert("512", None, None) == 512
    assert bs.convert("512B", None, None) == 512
    assert bs.convert("2KB", None, None) == 2000
    assert bs.convert("2KiB", None, None) == 2048
    assert bs.convert("1.5MiB", None, None) == int(1.5 * 1024 * 1024)
    assert bs.convert(" 3 gb ", None, None) == 3 * 1000**3
    assert bs.convert(4096, None, None) == 4096


def test_bytesize_invalid_inputs():
    bs = click.ByteSize()
    for bad in ("", "   ", "-5MB", "10XB", "abc", True):
        with pytest.raises(click.BadParameter):
            bs.convert(bad, None, None)


def test_bytesize_cli_option():
    @click.command()
    @click.option("--limit", type=click.ByteSize(), required=True)
    def cmd(limit):
        click.echo(f"limit={limit}")

    runner = CliRunner()
    ok = runner.invoke(cmd, ["--limit", "2MiB"])
    assert ok.exit_code == 0
    assert ok.output.strip() == f"limit={2 * 1024 * 1024}"

    bad = runner.invoke(cmd, ["--limit", "99ZZ"])
    assert bad.exit_code == 2
