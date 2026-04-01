#!/usr/bin/env python3
"""Valida consistencia de versoes e metadados entre marketplace.json e plugin.json.

Verificacoes realizadas:
  1. Versao em marketplace.json == versao em plugin.json  (com --fix corrige marketplace.json)
  2. CHANGELOG.md de cada plugin contem entrada para a versao atual
  3. plugin.json possui campo 'platforms' com ao menos um valor valido
  4. Campo 'platforms' em marketplace.json e plugin.json sao identicos

Uso:
    python scripts/validate-versions.py
    python scripts/validate-versions.py --fix  # corrige marketplace.json automaticamente
"""
import json
import sys
from pathlib import Path

VALID_PLATFORMS = {'claude-code', 'cursor'}


def main():
    fix_mode = '--fix' in sys.argv
    repo_root = Path(__file__).resolve().parent.parent

    marketplace_path = repo_root / '.claude-plugin' / 'marketplace.json'
    if not marketplace_path.exists():
        print('ERROR: .claude-plugin/marketplace.json not found')
        sys.exit(1)

    marketplace = json.loads(marketplace_path.read_text(encoding='utf-8'))
    plugins = marketplace.get('plugins', [])

    errors = []
    fixes_applied = 0

    for entry in plugins:
        name = entry.get('name', '?')
        marketplace_version = entry.get('version', '?')

        plugin_json_path = repo_root / 'plugins' / name / '.claude-plugin' / 'plugin.json'
        if not plugin_json_path.exists():
            errors.append(f'  {name}: plugin.json not found at {plugin_json_path}')
            continue

        plugin_data = json.loads(plugin_json_path.read_text(encoding='utf-8'))
        plugin_version = plugin_data.get('version', '?')

        # Check 1: version consistency
        if marketplace_version != plugin_version:
            if fix_mode:
                entry['version'] = plugin_version
                fixes_applied += 1
                print(f'  FIXED {name}: marketplace {marketplace_version} -> {plugin_version}')
            else:
                errors.append(
                    f'  {name}: marketplace.json={marketplace_version} '
                    f'!= plugin.json={plugin_version}'
                )
        else:
            print(f'  OK {name}: v{plugin_version}')

        # Check 2: platforms field in plugin.json
        plugin_platforms = plugin_data.get('platforms')
        if not plugin_platforms:
            errors.append(f'  {name}: plugin.json missing "platforms" field')
        elif not isinstance(plugin_platforms, list) or not plugin_platforms:
            errors.append(f'  {name}: plugin.json "platforms" must be a non-empty array')
        else:
            invalid = set(plugin_platforms) - VALID_PLATFORMS
            if invalid:
                errors.append(
                    f'  {name}: plugin.json "platforms" contains invalid values: {sorted(invalid)}'
                    f' (valid: {sorted(VALID_PLATFORMS)})'
                )

        # Check 3: platforms consistency between marketplace.json and plugin.json
        marketplace_platforms = entry.get('platforms')
        if plugin_platforms and marketplace_platforms is not None:
            if sorted(marketplace_platforms) != sorted(plugin_platforms):
                if fix_mode:
                    entry['platforms'] = plugin_platforms
                    fixes_applied += 1
                    print(
                        f'  FIXED {name}: marketplace platforms '
                        f'{marketplace_platforms} -> {plugin_platforms}'
                    )
                else:
                    errors.append(
                        f'  {name}: marketplace.json platforms={marketplace_platforms} '
                        f'!= plugin.json platforms={plugin_platforms}'
                    )
        elif plugin_platforms and marketplace_platforms is None:
            errors.append(
                f'  {name}: marketplace.json missing "platforms" field '
                f'(plugin.json has {plugin_platforms})'
            )

    # Check 4: CHANGELOG has entry for current version
    for entry in plugins:
        name = entry.get('name', '?')
        plugin_json_path = repo_root / 'plugins' / name / '.claude-plugin' / 'plugin.json'
        if not plugin_json_path.exists():
            continue

        plugin_data = json.loads(plugin_json_path.read_text(encoding='utf-8'))
        plugin_version = plugin_data.get('version', '?')

        changelog_path = repo_root / 'plugins' / name / 'CHANGELOG.md'
        if changelog_path.exists():
            changelog = changelog_path.read_text(encoding='utf-8')
            if f'[{plugin_version}]' not in changelog:
                errors.append(
                    f'  {name}: CHANGELOG.md missing entry for v{plugin_version}'
                )

    if fix_mode and fixes_applied > 0:
        marketplace_path.write_text(
            json.dumps(marketplace, indent=2, ensure_ascii=False) + '\n',
            encoding='utf-8',
        )
        print(f'\nFixed {fixes_applied} field(s) in marketplace.json')

    if errors:
        print('\nVALIDATION ERRORS FOUND:')
        for err in errors:
            print(err)
        print('\nRun "python scripts/validate-versions.py --fix" to auto-fix marketplace.json')
        sys.exit(1)
    else:
        print('\nAll checks passed.')


if __name__ == '__main__':
    main()
