import click
from click.testing import CliRunner


def test_conflicts_with_allows_single_and_defaults():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, conflicts_with=["as_json"])
    @click.option("--mode", default="fast", conflicts_with=["as_json"])
    def export(as_json, as_yaml, mode):
        click.echo(f"json={as_json} yaml={as_yaml} mode={mode}")

    runner = CliRunner()
    res1 = runner.invoke(export, ["--json"])
    assert res1.exit_code == 0
    assert res1.output.strip() == "json=True yaml=False mode=fast"

    res2 = runner.invoke(export, ["--yaml"])
    assert res2.exit_code == 0
    assert res2.output.strip() == "json=False yaml=True mode=fast"


def test_conflicts_with_rejects_both_options():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True)
    def export(as_json, as_yaml):
        click.echo("ok")

    runner = CliRunner()
    res = runner.invoke(export, ["--json", "--yaml"])
    assert res.exit_code == 2
    assert "--json" in res.output and "--yaml" in res.output
