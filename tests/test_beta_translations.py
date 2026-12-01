from pathlib import Path
import subprocess


def test_language_selection_and_persistence():
    root = Path(__file__).resolve().parents[1]
    subprocess.run(
        ['node', str(root / 'tests/beta_translations_ui.cjs'),
         str(root / 'deploy/vercel_demo/translations.js')],
        check=True, timeout=10,
    )
