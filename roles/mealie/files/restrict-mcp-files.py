"""Pinned upstream exposes arbitrary gateway paths through AI image import.
Keep text/URL AI import; filesystem transfers require a dedicated handover root.
"""
from pathlib import Path
import sysconfig

path = Path(sysconfig.get_paths()['purelib']) / 'tools/ai_import_tools.py'
source = path.read_text()
needle = '            images = []\n'
replacement = '''            if image_paths:
                raise ValueError("Server-side file paths are disabled; upload photos in Mealie or use a URL")
            images = []
'''
assert source.count(needle) == 1, 'Review the filesystem restriction after upstream upgrades'
assert replacement not in source
path.write_text(source.replace(needle, replacement))
