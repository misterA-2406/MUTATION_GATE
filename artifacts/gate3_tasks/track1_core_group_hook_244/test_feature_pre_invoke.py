import click
from click.testing import CliRunner


def test_group_pre_invoke_order_and_params():
    events = []

    @click.group()
    def cli():
        pass

    @cli.pre_invoke()
    def audit(ctx, cmd_name, params):
        events.append(("pre", cmd_name, params["count"]))

    @cli.result_callback()
    def after(result):
        events.append(("post", result))

    @cli.command()
    @click.option("--count", type=int, default=1)
    def run(count):
        events.append(("cmd", count))
        return count * 2

    res = CliRunner().invoke(cli, ["run", "--count", "3"])
    assert res.exit_code == 0
    assert events == [("pre", "run", 3), ("cmd", 3), ("post", 6)]


def test_group_pre_invoke_abort_blocks_subcommand():
    ran = []

    @click.group()
    def cli():
        pass

    @cli.pre_invoke()
    def guard(ctx, cmd_name, params):
        raise click.ClickException("blocked by policy")

    @cli.command()
    def deploy():
        ran.append(True)

    res = CliRunner().invoke(cli, ["deploy"])
    assert res.exit_code == 1
    assert "blocked by policy" in res.output
    assert ran == []
