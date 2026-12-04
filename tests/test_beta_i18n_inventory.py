from pathlib import Path
import subprocess


def test_fixed_bilingual_interface_inventory():
    root = Path(__file__).resolve().parents[1]
    subprocess.run(['node', str(root / 'tests/beta_i18n_inventory.cjs'), str(root)],
                   check=True, timeout=10)
