from pathlib import Path
import subprocess


def test_admin_overview_rendering():
    root = Path(__file__).resolve().parents[1]
    subprocess.run(['node', str(root / 'tests/beta_admin_ui.cjs'),
                    str(root / 'deploy/vercel_demo/admin.js')], check=True, timeout=10)
