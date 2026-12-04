import json
import pytest
import click
from click.testing import CliRunner


def test_default_map_file_json_and_toml_precedence(tmp_path):
    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option("--host", default="localhost", envvar="APP_HOST")
    @click.option("--port", type=int, default=8000)
    def serve(host, port):
        click.echo(f"{host}:{port}")

    runner = CliRunner()
    cfg_json = tmp_path / "cfg.json"
    cfg_json.write_text(json.dumps({"serve": {"host": "0.0.0.0", "port": 9000}}), encoding="utf-8")

    res_base = runner.invoke(cli, ["serve"])
    assert res_base.output.strip() == "localhost:8000"

    res_cfg = runner.invoke(cli, ["serve"], default_map_file=str(cfg_json))
    assert res_cfg.exit_code == 0, res_cfg.output
    assert res_cfg.output.strip() == "0.0.0.0:9000"

    res_env = runner.invoke(cli, ["serve"], env={"APP_HOST": "env.local"}, default_map_file=str(cfg_json))
    assert res_env.exit_code == 0, res_env.output
    assert res_env.output.strip() == "env.local:9000"

    res_cli = runner.invoke(cli, ["serve", "--port", "7777"], default_map_file=str(cfg_json))
    assert res_cli.exit_code == 0, res_cli.output
    assert res_cli.output.strip() == "0.0.0.0:7777"

    cfg_toml = tmp_path / "cfg.toml"
    cfg_toml.write_text("[serve]" + chr(10) + 'host = "toml.local"' + chr(10) + "port = 8081" + chr(10), encoding="utf-8")
    res_toml = runner.invoke(cli, ["serve"], default_map_file=str(cfg_toml))
    assert res_toml.exit_code == 0, res_toml.output
    assert res_toml.output.strip() == "toml.local:8081"


def test_default_map_file_missing_raises_click_exception():
    @click.command()
    def cmd():
        pass

    with pytest.raises(click.ClickException):
        cmd.make_context("cmd", [], default_map_file="nonexistent.json")
