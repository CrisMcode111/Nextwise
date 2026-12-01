from pathlib import Path
import subprocess


def test_account_gate():
    root=Path(__file__).resolve().parents[1]
    subprocess.run(['node',str(root/'tests/beta_bootstrap_ui.cjs'),str(root/'deploy/vercel_demo/bootstrap.js')],check=True,timeout=10)
