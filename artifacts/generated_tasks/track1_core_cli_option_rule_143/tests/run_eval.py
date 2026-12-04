"""Harbor container evaluator for Track 1 Click tasks."""
import json
import pathlib
import shutil
import subprocess
import sys

APP_DIR = pathlib.Path("/app")
TESTS_DIR = pathlib.Path("/tests")
VERIFIER_DIR = pathlib.Path("/logs/verifier")
VERIFIER_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    pass_to_pass = json.loads((TESTS_DIR / "pass_to_pass.json").read_text(encoding="utf-8"))
    fail_to_pass = json.loads((TESTS_DIR / "fail_to_pass.json").read_text(encoding="utf-8"))

    # Copy feature test files into /app/tests/
    for tf in TESTS_DIR.glob("test_feature_*.py"):
        shutil.copy2(tf, APP_DIR / "tests" / tf.name)

    # 1. Run regression suite (pass_to_pass)
    reg_res = subprocess.run(
        [sys.executable, "-m", "pytest", *pass_to_pass, "-q"],
        cwd=APP_DIR,
        capture_output=True,
        text=True,
    )
    (VERIFIER_DIR / "regression.log").write_text(
        reg_res.stdout + "\n" + reg_res.stderr, encoding="utf-8"
    )
    if reg_res.returncode != 0:
        (VERIFIER_DIR / "reward.txt").write_text("0.0\n", encoding="utf-8")
        print(f"REGRESSION FAILED (rc={reg_res.returncode}); reward=0.0")
        return

    # 2. Run each feature test (fail_to_pass) individually to compute fractional reward
    passed = 0
    feat_logs = []
    for nodeid in fail_to_pass:
        r = subprocess.run(
            [sys.executable, "-m", "pytest", nodeid, "-q"],
            cwd=APP_DIR,
            capture_output=True,
            text=True,
        )
        feat_logs.append(f"=== {nodeid} (rc={r.returncode}) ===\n{r.stdout}{r.stderr}")
        if r.returncode == 0:
            passed += 1

    (VERIFIER_DIR / "feature.log").write_text("\n".join(feat_logs), encoding="utf-8")
    total = len(fail_to_pass)
    reward = 1.0 if (total > 0 and passed == total) else (passed / total if total > 0 else 0.0)
    (VERIFIER_DIR / "reward.txt").write_text(f"{reward:.4f}\n", encoding="utf-8")
    print(f"FEATURE TESTS: {passed}/{total} passed; reward={reward:.4f}")


if __name__ == "__main__":
    main()
