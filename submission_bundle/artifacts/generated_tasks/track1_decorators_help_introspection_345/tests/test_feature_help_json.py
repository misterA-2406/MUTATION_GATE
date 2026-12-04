import json
import click
from click.testing import CliRunner


def test_help_json_option_outputs_schema_without_running_command():
    called = []

    @click.group()
    @click.help_json_option()
    def cli():
        called.append("group")

    @cli.command()
    @click.option("--count", type=int, default=2)
    def build(count):
        called.append("build")

    res = CliRunner().invoke(cli, ["--help-json"])
    assert res.exit_code == 0
    assert called == []
    payload = json.loads(res.output)
    assert payload["command"]["name"] == "cli"
    assert "build" in payload["command"]["commands"]
